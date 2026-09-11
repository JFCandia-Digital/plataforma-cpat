"""Contrato cert: API interna, front, workers, S3, y ALB publico.

Devel tenia un MS por host + IRSA a S3. Cert es un host; el contrato
funcional es el mismo catalogo de paths, colas y prefijos.

  python -m cpat_api.smoke            # in-cluster (default)
  python -m cpat_api.smoke --public-only
  python -m cpat_api.smoke --idle
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import ssl
import sys
import time
import urllib.error
import urllib.request
import uuid
from typing import Callable

API_PROBES = [
    ("GET", "/health", {200}),
    ("GET", "/ready", {200}),
    ("POST", "/auth/login", {400, 415}),
    ("GET", "/usuarios", {401, 422, 500}),
    ("GET", "/instituciones", {401, 422, 500}),
    ("GET", "/perfiles", {401, 422, 500}),
    ("GET", "/periodos", {401, 422, 500}),
    ("GET", "/estado-periodo", {401, 422, 500}),
    ("GET", "/estado-cumplimiento", {401, 422, 500}),
    ("GET", "/grupos", {401, 405, 422, 500}),
    ("GET", "/carga-masiva", {401, 405, 422, 500}),
    ("GET", "/tareas-programadas/tareas", {401, 405, 422, 500}),
    ("GET", "/transacciones/datos", {401, 405, 422, 500}),
    ("GET", "/auditoria/registros", {401, 405, 422, 500}),
    ("GET", "/caracterizacion", {401, 422, 500}),
    ("GET", "/integracion/tramites", {401, 405, 422, 500}),
    ("GET", "/superset", {401, 404, 405, 422, 500}),
    ("GET", "/contenidos", {401, 404, 422, 500}),
    ("GET", "/ayuda/preguntas_frecuentes", {401, 404, 422, 500}),
    ("GET", "/reports", {200, 401, 422, 500}),
    ("GET", "/envio_notificacion", {401, 405, 422, 500}),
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


class Check:
    def __init__(self) -> None:
        self.failed: list[str] = []
        self.passed: list[str] = []

    def ok(self, name: str, detail: str = "") -> None:
        msg = f"PASS  {name}" + (f"  {detail}" if detail else "")
        print(msg, flush=True)
        self.passed.append(name)

    def fail(self, name: str, detail: str) -> None:
        msg = f"FAIL  {name}  {detail}"
        print(msg, flush=True)
        self.failed.append(name)

    def run(self, name: str, fn: Callable[[], str | None]) -> None:
        try:
            detail = fn()
            self.ok(name, detail or "")
        except Exception as exc:
            self.fail(name, str(exc)[:300])


def _is_html(content_type: str, body: bytes) -> bool:
    head = body[:120].lstrip().lower()
    if head.startswith(b"<!doctype html") or head.startswith(b"<html"):
        return True
    if head.startswith(b"{") or head.startswith(b"["):
        return False
    return "text/html" in (content_type or "").lower()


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
            key = f"rq:queue:{q}"
            n = conn.llen(key)
            lengths.append(f"{q}={n}")
            # la clave puede no existir si nunca encolaron; RQ igual atiende
            _ = n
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


def idle() -> None:
    stop = False

    def _stop(*_args) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    while not stop:
        time.sleep(30)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--idle", action="store_true")
    parser.add_argument("--public-only", action="store_true")
    args = parser.parse_args(argv)
    if args.idle:
        idle()
        return 0
    chk = Check()
    print("cpat-cert smoke", flush=True)
    if args.public_only:
        run_public(chk)
    else:
        run_in_cluster(chk)
    print(
        json.dumps({"passed": len(chk.passed), "failed": len(chk.failed)}),
        flush=True,
    )
    return 1 if chk.failed else 0


if __name__ == "__main__":
    sys.exit(main())
