"""Contrato cert: API interna, front, workers, S3, y ALB publico.

Devel tenia un MS por host + IRSA a S3. Cert es un host; el contrato
funcional es el mismo catalogo de paths, colas y prefijos.

  python -m cpat_api.smoke            # in-cluster (default)
  python -m cpat_api.smoke --public-only
  python -m cpat_api.smoke --idle     # HTTP en :8000  →  /_smoke
"""

from __future__ import annotations

import argparse
import html
import json
import os
import signal
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable
from urllib.parse import parse_qs, urlparse

AUTHN = {401, 403, 405, 422, 500}

API_PROBES = [
    ("GET", "/health", {200}),
    ("GET", "/ready", {200}),
    ("POST", "/auth/login", {400, 415}),
    ("GET", "/usuarios", AUTHN),
    ("GET", "/instituciones", AUTHN),
    ("GET", "/perfiles", AUTHN),
    ("GET", "/periodos", AUTHN),
    ("GET", "/estado-periodo", AUTHN),
    ("GET", "/estado-cumplimiento", AUTHN),
    ("GET", "/grupos", AUTHN),
    ("GET", "/carga-masiva", AUTHN),
    ("GET", "/tareas-programadas/tareas", AUTHN),
    ("GET", "/transacciones/datos", AUTHN),
    ("GET", "/auditoria/registros", AUTHN),
    ("GET", "/caracterizacion", AUTHN),
    ("GET", "/integracion/tramites", AUTHN),
    ("GET", "/superset", AUTHN | {404}),
    ("GET", "/contenidos", AUTHN | {404}),
    ("GET", "/ayuda/preguntas_frecuentes", AUTHN | {404}),
    ("GET", "/reports", {200} | AUTHN),
    ("GET", "/envio_notificacion", AUTHN),
]

SPA_PROBES = [
    ("GET", "/", {200}),
    ("GET", "/callback/claveunica", {200}),
]

QUEUES = (
    "administracion_process",
    "auditoria",
    "rnt_integracion",
    "reportes",
)

S3_PREFIXES = (
    "cargas",
    "documentos",
    "errores",
    "plantillas",
    "reports",
    "transacciones",
    "versiones",
)

WORKER_MIN = 4

_LAST: dict | None = None
_LOCK = threading.Lock()
_RUNNING = False


class Check:
    def __init__(self) -> None:
        self.rows: list[tuple[bool, str, str]] = []

    @property
    def failed(self) -> list[str]:
        return [name for ok, name, _ in self.rows if not ok]

    @property
    def passed(self) -> list[str]:
        return [name for ok, name, _ in self.rows if ok]

    def ok(self, name: str, detail: str = "") -> None:
        msg = f"PASS  {name}" + (f"  {detail}" if detail else "")
        print(msg, flush=True)
        self.rows.append((True, name, detail or ""))

    def fail(self, name: str, detail: str) -> None:
        msg = f"FAIL  {name}  {detail}"
        print(msg, flush=True)
        self.rows.append((False, name, detail))

    def run(self, name: str, fn: Callable[[], str | None]) -> None:
        try:
            detail = fn()
            self.ok(name, detail or "")
        except Exception as exc:
            self.fail(name, str(exc)[:300])


def _is_html(content_type: str, body: bytes) -> bool:
    del content_type
    head = body[:120].lstrip().lower()
    return head.startswith(b"<!doctype html") or head.startswith(b"<html")


def _fetch(url: str, method: str = "GET", timeout: int = 20):
    ctx = ssl.create_default_context()
    req = urllib.request.Request(url, method=method)
    req.add_header("Accept", "*/*")
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            body = resp.read(4096)
            return resp.status, resp.headers.get("Content-Type", ""), body
    except urllib.error.HTTPError as err:
        body = err.read(4096)
        return err.code, err.headers.get("Content-Type", ""), body


def _must_be_api(name: str, url: str, method: str, allowed: set[int], chk: Check) -> None:
    def _inner() -> str:
        status, ctype, body = _fetch(url, method)
        if _is_html(ctype, body):
            raise RuntimeError(f"HTML (ALB/SPA) status={status} type={ctype}")
        if status not in allowed:
            snippet = body[:80].decode("utf-8", "replace").replace("\n", " ")
            raise RuntimeError(f"status={status} allowed={sorted(allowed)} body={snippet}")
        return f"status={status} type={ctype.split(';')[0]}"

    chk.run(name, _inner)


def _must_be_spa(name: str, url: str, chk: Check) -> None:
    def _inner() -> str:
        status, ctype, body = _fetch(url, "GET")
        if status != 200:
            raise RuntimeError(f"status={status}")
        if not _is_html(ctype, body):
            raise RuntimeError(f"no HTML type={ctype}")
        return f"status={status}"

    chk.run(name, _inner)


def run_http_suite(base: str, label: str, chk: Check, *, spa: bool) -> None:
    base = base.rstrip("/")
    if spa:
        for method, path, _allowed in SPA_PROBES:
            _must_be_spa(f"{label} {path}", f"{base}{path}", chk)
        return
    for method, path, allowed in API_PROBES:
        _must_be_api(f"{label} {method} {path}", f"{base}{path}", method, allowed, chk)


def run_redis(chk: Check) -> None:
    host = os.getenv("REDIS_HOST", "redis")
    port = int(os.getenv("REDIS_PORT") or "6379")

    def _ping() -> str:
        import redis

        conn = redis.Redis(host=host, port=port, socket_timeout=5)
        if conn.ping() is not True:
            raise RuntimeError("PING no PONG")
        return f"{host}:{port}"

    chk.run("redis ping", _ping)

    def _queues() -> str:
        import redis

        conn = redis.Redis(host=host, port=port, socket_timeout=5)
        missing = []
        lengths = []
        for q in QUEUES:
            n = conn.llen(f"rq:queue:{q}")
            lengths.append(f"{q}={n}")
        workers = conn.keys("rq:worker:*")
        if len(workers) < WORKER_MIN:
            missing.append(f"workers={len(workers)}<{WORKER_MIN}")
        if missing:
            raise RuntimeError(" ".join(missing) + " " + " ".join(lengths))
        return f"workers={len(workers)} " + " ".join(lengths)

    chk.run("redis workers+queues", _queues)


def run_s3(chk: Check) -> None:
    bucket = os.getenv("S3_BUCKET_NAME", "bucket-cpat-cert")
    region = os.getenv("AWS_REGION", "us-west-2")

    def _creds() -> str:
        import boto3

        ident = boto3.client("sts", region_name=region).get_caller_identity()
        arn = ident.get("Arn", "")
        if "cpat-cert-api-s3" not in arn:
            raise RuntimeError(f"no IRSA cpat-cert-api-s3 arn={arn[:120]}")
        return arn[:100]

    chk.run("sts identity", _creds)

    def _prefixes() -> str:
        import boto3

        s3 = boto3.client("s3", region_name=region)
        resp = s3.list_objects_v2(Bucket=bucket, Delimiter="/")
        found = {p["Prefix"].rstrip("/") for p in resp.get("CommonPrefixes") or []}
        missing = [p for p in S3_PREFIXES if p not in found]
        if missing:
            raise RuntimeError(f"faltan prefijos {missing} hay={sorted(found)}")
        return ",".join(sorted(found))

    chk.run("s3 prefixes", _prefixes)

    def _canary() -> str:
        import boto3

        s3 = boto3.client("s3", region_name=region)
        key = f"_smoke/{uuid.uuid4().hex}.txt"
        body = b"cpat-cert-smoke"
        s3.put_object(Bucket=bucket, Key=key, Body=body)
        got = s3.get_object(Bucket=bucket, Key=key)["Body"].read()
        if got != body:
            raise RuntimeError("get mismatch")
        s3.delete_object(Bucket=bucket, Key=key)
        return key

    chk.run("s3 canary put/get/delete", _canary)


def run_in_cluster(chk: Check) -> None:
    api = os.getenv("SMOKE_API_INTERNAL", "http://cpat-api:8000")
    front = os.getenv("SMOKE_FRONT_INTERNAL", "http://frontend")
    run_http_suite(api, "api-int", chk, spa=False)
    run_http_suite(front, "front-int", chk, spa=True)
    run_redis(chk)
    run_s3(chk)


def run_public(chk: Check) -> None:
    public = os.getenv("SMOKE_PUBLIC_BASE", "https://cpat.cert.digital.gob.cl")
    run_http_suite(public, "alb-api", chk, spa=False)
    run_http_suite(public, "alb-spa", chk, spa=True)


def execute_suite(*, public_only: bool) -> Check:
    chk = Check()
    print("cpat-cert smoke", flush=True)
    if public_only:
        run_public(chk)
    else:
        run_in_cluster(chk)
    print(
        json.dumps({"passed": len(chk.passed), "failed": len(chk.failed)}),
        flush=True,
    )
    return chk


def _store(chk: Check, elapsed_s: float) -> dict:
    global _LAST
    payload = {
        "when": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "elapsed_s": round(elapsed_s, 1),
        "passed": len(chk.passed),
        "failed": len(chk.failed),
        "ok": not chk.failed,
        "rows": [{"ok": ok, "name": name, "detail": detail} for ok, name, detail in chk.rows],
    }
    _LAST = payload
    return payload


def run_and_store() -> dict:
    global _RUNNING
    with _LOCK:
        if _RUNNING:
            return _LAST or {}
        _RUNNING = True
    try:
        started = time.time()
        chk = execute_suite(public_only=False)
        return _store(chk, time.time() - started)
    finally:
        _RUNNING = False


def _page(result: dict | None) -> bytes:
    running = _RUNNING
    if not result:
        body = (
            "<p>Todavía no hay una corrida. Pulsa el botón o espera unos segundos.</p>"
        )
        tone = "#666"
        summary = "sin datos"
    else:
        tone = "#0d6b3a" if result["ok"] else "#a32020"
        summary = f"{result['passed']} ok · {result['failed']} fallos · {result['elapsed_s']}s"
        rows_html = []
        for row in result["rows"]:
            mark = "OK" if row["ok"] else "FALLO"
            color = "#0d6b3a" if row["ok"] else "#a32020"
            rows_html.append(
                "<tr>"
                f"<td style=\"color:{color};font-weight:600;width:5rem\">{mark}</td>"
                f"<td>{html.escape(row['name'])}</td>"
                f"<td style=\"color:#555\">{html.escape(row['detail'])}</td>"
                "</tr>"
            )
        body = (
            f"<p style=\"color:{tone};font-size:1.1rem\">{html.escape(summary)}</p>"
            f"<p style=\"color:#666\">Última corrida: {html.escape(result['when'])}</p>"
            "<table><thead><tr><th></th><th>Chequeo</th><th>Detalle</th></tr></thead>"
            f"<tbody>{''.join(rows_html)}</tbody></table>"
        )
    wait = "<p>Ejecutando el contrato… recarga en unos segundos.</p>" if running else ""
    page = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>CPAT cert · contrato</title>
  <style>
    body {{ font-family: ui-sans-serif, system-ui, sans-serif; margin: 0; background: #f4f4f1; color: #1a1a1a; }}
    main {{ max-width: 960px; margin: 0 auto; padding: 2rem 1.25rem 3rem; }}
    h1 {{ font-size: 1.35rem; font-weight: 650; margin: 0 0 .35rem; }}
    .sub {{ color: #555; margin: 0 0 1.25rem; }}
    a {{ color: #0b4f8a; }}
    button {{ background: #1a1a1a; color: #fff; border: 0; padding: .55rem 1rem; cursor: pointer; }}
    button:disabled {{ opacity: .5; cursor: wait; }}
    table {{ width: 100%; border-collapse: collapse; background: #fff; margin-top: 1rem; }}
    th, td {{ text-align: left; padding: .55rem .7rem; border-bottom: 1px solid #ddd; vertical-align: top; font-size: .92rem; }}
    th {{ font-size: .75rem; text-transform: uppercase; letter-spacing: .04em; color: #666; }}
  </style>
</head>
<body>
  <main>
    <h1>Contrato CPAT cert</h1>
    <p class="sub">API interna, front, Redis, workers RQ y S3 (mismos prefijos que devel, un bucket).</p>
    <form method="get" action="/_smoke">
      <input type="hidden" name="run" value="1">
      <button type="submit" {"disabled" if running else ""}>Correr ahora</button>
      <a href="https://cpat.cert.digital.gob.cl/" style="margin-left:1rem">Ir a la app</a>
    </form>
    {wait}
    {body}
  </main>
</body>
</html>
"""
    return page.encode("utf-8")


class SmokeHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _send(self, code: int, body: bytes, content_type: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        if path in ("/health", "/ready", "/_smoke/health"):
            body = json.dumps({"status": "ok", "app": "cpat-smoke"}).encode()
            self._send(200, body, "application/json")
            return
        if path in ("/", "/_smoke"):
            qs = parse_qs(parsed.query)
            if qs.get("run") == ["1"]:
                threading.Thread(target=run_and_store, daemon=True).start()
                self.send_response(303)
                self.send_header("Location", "/_smoke")
                self.end_headers()
                return
            self._send(200, _page(_LAST), "text/html; charset=utf-8")
            return
        self._send(404, b'{"status":"not found"}', "application/json")


def idle() -> None:
    server = ThreadingHTTPServer(("0.0.0.0", 8000), SmokeHandler)

    def _stop(*_args) -> None:
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    threading.Thread(target=run_and_store, daemon=True).start()
    print("cpat-smoke http://0.0.0.0:8000/_smoke", flush=True)
    server.serve_forever()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--idle", action="store_true")
    parser.add_argument("--public-only", action="store_true")
    args = parser.parse_args(argv)
    if args.idle:
        idle()
        return 0
    chk = execute_suite(public_only=args.public_only)
    return 1 if chk.failed else 0


if __name__ == "__main__":
    sys.exit(main())
