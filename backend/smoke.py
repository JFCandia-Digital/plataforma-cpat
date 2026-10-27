"""Contrato cert: flujos del monolito, front, workers, S3 y ALB.

Cómo leer el panel: docs/smoke.md (pestañas, marcas, JSON editable).

  python -m backend.smoke
  python -m backend.smoke --public-only
  python -m backend.smoke --idle     # HTTP :8000  →  /_smoke
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import os
import re
import shlex
import signal
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable
from urllib.parse import parse_qs, urlparse

from backend.smoke_catalog import (
    Probe,
    HTTP_PROBES,
    SESSION_PROBES,
    TUTORIAL_STEPS,
    advice_for,
    advice_for_infra,
    evaluate,
    probe_by_id,
    probes_for,
    row_in_tab_scope,
    tab_for,
)
from backend.smoke_ui import render_page, view_payload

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
_LIVE = False
_STARTED = 0.0
_FOCUS = "#guia"
INFRA_N = 5


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def http_error_302(self, req, fp, code, msg, headers):
        raise urllib.error.HTTPError(req.full_url, code, msg, headers, fp)

    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302


_OPENER = urllib.request.build_opener(
    _NoRedirect,
    urllib.request.HTTPSHandler(context=ssl.create_default_context()),
    urllib.request.HTTPHandler(),
)


class Check:
    def __init__(self) -> None:
        self.rows: list[dict] = []

    @property
    def failed(self) -> list[str]:
        return [r["name"] for r in self.rows if not r.get("ok")]

    @property
    def passed(self) -> list[str]:
        return [r["name"] for r in self.rows if r.get("ok") and not r.get("warn")]

    @property
    def warned(self) -> list[str]:
        return [r["name"] for r in self.rows if r.get("ok") and r.get("warn")]

    def add(self, row: dict) -> None:
        name = row.get("name") or row.get("title") or row.get("id") or "?"
        row["name"] = name
        mark = "FAIL" if not row.get("ok") else ("WARN" if row.get("warn") else "PASS")
        print(f"{mark}  {name}  {row.get('detail') or row.get('verdict') or ''}", flush=True)
        self.rows.append(row)
        if _LIVE:
            _upsert_row(row)

    def run(self, name: str, fn: Callable[[], str | None], **meta) -> None:
        try:
            detail = fn() or ""
            row = {"ok": True, "warn": False, "name": name, "title": name, "detail": detail, **meta}
            row.update(advice_for_infra(row))
            self.add(row)
        except Exception as exc:
            row = {
                "ok": False,
                "warn": False,
                "name": name,
                "title": name,
                "detail": str(exc)[:400],
                "verdict": str(exc)[:400],
                **meta,
            }
            row.update(advice_for_infra(row))
            self.add(row)


def _venv_site_packages() -> None:
    """El entrypoint activa el venv; kubectl/args a veces no. El mint debe hallar flask-jwt igual."""
    root = os.getenv("VENV_PATH") or "/opt/pysetup/.venv"
    for ver in ("python3.13", "python3.12", "python3.11"):
        path = os.path.join(root, "lib", ver, "site-packages")
        if os.path.isdir(path) and path not in sys.path:
            sys.path.insert(0, path)
            return


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _mint_hs256_stdlib(secret: str, rut: str) -> str:
    """HS256 compatible con flask-jwt-extended 4 (access + csrf claim). Sin PyJWT."""
    now = int(time.time())
    payload = {
        "fresh": False,
        "iat": now,
        "nbf": now - 60,
        "exp": now + 15 * 60,
        "jti": uuid.uuid4().hex,
        "type": "access",
        "sub": str(rut),
        "csrf": uuid.uuid4().hex,
    }
    header = _b64url(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    body = _b64url(json.dumps(payload, separators=(",", ":")).encode())
    sig = hmac.new(secret.encode("utf-8"), f"{header}.{body}".encode(), hashlib.sha256).digest()
    return f"{header}.{body}.{_b64url(sig)}"


def mint_access_token(rut: str) -> str:
    """JWT access Flask, mismo secret que Gunicorn (módulo autenticacion)."""
    secret = os.getenv("JWT_SECRET_KEY") or ""
    if not secret:
        return ""
    _venv_site_packages()
    try:
        from flask import Flask
        from flask_jwt_extended import JWTManager, create_access_token

        app = Flask("cpat-smoke-jwt")
        app.config["JWT_SECRET_KEY"] = secret
        app.config["JWT_TOKEN_LOCATION"] = ["headers"]
        app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(minutes=15)
        JWTManager(app)
        with app.app_context():
            return create_access_token(identity=str(rut))
    except Exception:
        pass
    try:
        import jwt as pyjwt

        now = int(time.time())
        payload = {
            "fresh": False,
            "iat": now,
            "nbf": now - 60,
            "exp": now + 15 * 60,
            "jti": uuid.uuid4().hex,
            "type": "access",
            "sub": str(rut),
            "csrf": uuid.uuid4().hex,
        }
        token = pyjwt.encode(payload, secret, algorithm="HS256")
        return token if isinstance(token, str) else token.decode("utf-8")
    except Exception:
        return _mint_hs256_stdlib(secret, rut)


def _mint_refresh_hs256(secret: str, rut: str) -> str:
    now = int(time.time())
    payload = {
        "fresh": False,
        "iat": now,
        "nbf": now - 60,
        "exp": now + 4 * 3600,
        "jti": uuid.uuid4().hex,
        "type": "refresh",
        "sub": str(rut),
        "csrf": uuid.uuid4().hex,
    }
    header = _b64url(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    body = _b64url(json.dumps(payload, separators=(",", ":")).encode())
    sig = hmac.new(secret.encode("utf-8"), f"{header}.{body}".encode(), hashlib.sha256).digest()
    return f"{header}.{body}.{_b64url(sig)}"


def mint_refresh_token(rut: str) -> str:
    """Refresh JWT para POST /refresh (jwt_required refresh=True)."""
    secret = os.getenv("JWT_SECRET_KEY") or ""
    if not secret:
        return ""
    _venv_site_packages()
    try:
        from flask import Flask
        from flask_jwt_extended import JWTManager, create_refresh_token

        app = Flask("cpat-smoke-jwt-refresh")
        app.config["JWT_SECRET_KEY"] = secret
        app.config["JWT_TOKEN_LOCATION"] = ["headers"]
        app.config["JWT_REFRESH_TOKEN_EXPIRES"] = timedelta(hours=4)
        JWTManager(app)
        with app.app_context():
            return create_refresh_token(identity=str(rut))
    except Exception:
        pass
    try:
        import jwt as pyjwt

        now = int(time.time())
        payload = {
            "fresh": False,
            "iat": now,
            "nbf": now - 60,
            "exp": now + 4 * 3600,
            "jti": uuid.uuid4().hex,
            "type": "refresh",
            "sub": str(rut),
            "csrf": uuid.uuid4().hex,
        }
        token = pyjwt.encode(payload, secret, algorithm="HS256")
        return token if isinstance(token, str) else token.decode("utf-8")
    except Exception:
        return _mint_refresh_hs256(secret, rut)


def _ficha() -> dict:
    """RUT / OAE / perfil sin firmar un JWT (summarize no debe mintar en cada fila)."""
    prev = ((_LAST or {}).get("session") or {}).get("oae")
    return {
        "rut": os.getenv("SMOKE_RUT") or "44444444",
        "oae": os.getenv("SMOKE_OAE") or prev or "578",
        "perfil": os.getenv("SMOKE_PERFIL") or "1",
    }


def session_ctx() -> dict:
    ficha = _ficha()
    return {**ficha, "jwt": mint_access_token(ficha["rut"])}


def merge_ctx(override: dict | None) -> dict:
    """Sesión mint del pod, o JWT/RUT/OAE/perfil que mandó el operador (no va en la URL)."""
    ctx = session_ctx()
    if not override:
        return ctx
    for key in ("rut", "oae", "perfil"):
        val = override.get(key)
        if val:
            ctx[key] = str(val)
    if override.get("jwt"):
        ctx["jwt"] = str(override["jwt"])
    return ctx


AUTH_KINDS = {"session200", "jwt", "headers", "perm", "gap_write", "public_legacy", "flask400"}
OPERATE_KINDS = {"session200", "jwt", "headers", "perm", "public_legacy"}
_TAB_IDS = {"guia", "sesion", "puerta", "negocio", "infra"}


def expected_count(kind: str = "all") -> int:
    kind = (kind or "all").strip().lower().replace("sesión", "sesion")
    if kind in ("all", "run", ""):
        return len(HTTP_PROBES) + len(SESSION_PROBES) + INFRA_N
    if kind == "puerta":
        return sum(1 for p in HTTP_PROBES if tab_for(p) == "puerta")
    if kind == "negocio":
        return len(SESSION_PROBES)
    if kind == "infra":
        return INFRA_N
    if kind == "guia":
        return len(TUTORIAL_STEPS)
    if kind == "sesion":
        return 1
    return 0


def _empty_payload(expected: int, scope: str = "all") -> dict:
    return {
        "when": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "elapsed_s": 0,
        "passed": 0,
        "warned": 0,
        "failed": 0,
        "ok": True,
        "rows": [],
        "session": {},
        "expected": expected,
        "meter_scope": scope or "all",
    }


def _reset_live(expected: int, scope: str = "all") -> None:
    global _LAST
    with _LOCK:
        _LAST = _empty_payload(expected, scope)


def _prepare_scope_run(scope: str) -> None:
    """Corrida de una pestaña: la barra cuenta solo esa; las otras filas se quedan."""
    global _LAST
    scope = (scope or "all").strip().lower().replace("sesión", "sesion")
    if scope not in _TAB_IDS:
        scope = "all"
    if scope == "all":
        _reset_live(expected_count("all"), "all")
        return
    expected = expected_count(scope)
    with _LOCK:
        prev = _LAST or _empty_payload(expected, scope)
        rows = [r for r in (prev.get("rows") or []) if not row_in_tab_scope(r, scope)]
        failed = [r for r in rows if not r.get("ok")]
        warned = [r for r in rows if r.get("ok") and r.get("warn")]
        passed = [r for r in rows if r.get("ok") and not r.get("warn")]
        _LAST = {
            **prev,
            "rows": rows,
            "passed": len(passed),
            "warned": len(warned),
            "failed": len(failed),
            "ok": not failed,
            "elapsed_s": 0,
            "expected": expected,
            "meter_scope": scope,
            "when": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            "session": summarize_session(rows),
        }


def _set_running(on: bool, focus: str | None = None) -> bool:
    global _RUNNING, _LIVE, _STARTED, _FOCUS
    with _LOCK:
        if on:
            if _RUNNING:
                return False
            _RUNNING = True
            _LIVE = True
            _STARTED = time.time()
            if focus:
                _FOCUS = focus if str(focus).startswith("#") else "#" + str(focus)
            return True
        _RUNNING = False
        _LIVE = False
        return True
# GET/POST que no se firman: mutan, encolan, o piden un id que el panel no tiene.
NON_OPERATE_IDS = {
    "tx-uploadurl",
    "tx-validacion",
    "aud-detalle",
    "car-integracion-post",
    "car-superset-post",
    "car-actualizacion-codigos-post",
    "adm-proceso",
    "tx-delete",
}
_UNSET = object()
_INTISH_KEYS = {
    "rut",
    "oae",
    "perfil",
    "perfil_cierre",
    "nivel_notificacion",
    "doc_type",
    "from_id",
    "id",
}


def ctx_from_headers(headers) -> dict | None:
    """JWT y ficha que mandó el operador (headers, no query). Sin nada, None."""
    auth = headers.get("Authorization") or headers.get("authorization") or ""
    token = auth.split(" ", 1)[1].strip() if auth.lower().startswith("bearer ") else ""
    override = {
        "jwt": token,
        "rut": (headers.get("X-Smoke-Rut") or "").strip(),
        "oae": (headers.get("X-Smoke-Oae") or "").strip(),
        "perfil": (headers.get("X-Smoke-Perfil") or "").strip(),
    }
    if not token and not override["rut"] and not override["oae"] and not override["perfil"]:
        return None
    return merge_ctx(override)


def issue_operator_token(override: dict | None = None) -> dict:
    """Firma un access de prueba y lo entrega solo por POST JSON, no en el HTML."""
    clean = {
        key: str(val)
        for key, val in (override or {}).items()
        if key in ("rut", "oae", "perfil") and val
    }
    ctx = merge_ctx(clean)
    ctx["jwt"] = mint_access_token(ctx["rut"])
    if not ctx["jwt"]:
        return {
            "ok": False,
            "token": "",
            "rut": ctx["rut"],
            "oae": ctx["oae"],
            "perfil": ctx["perfil"],
            "ttl_min": 15,
            "whoami_status": None,
            "verdict": "Falta JWT_SECRET_KEY en el pod smoke. Sin secret no se firma.",
        }
    row = execute_one("ses-whoami", ctx)
    _upsert_row(row)
    oae = row.get("scope_oae") or ctx["oae"]
    status = row.get("status")
    ok = status == 200
    if ok:
        verdict = f"Token listo · RUT {ctx['rut']} · institución {oae} · 15 min."
    else:
        verdict = f"Se firmó el JWT pero GET /usuarios/{ctx['rut']} respondió {status}."
    return {
        "ok": ok,
        "token": ctx["jwt"],
        "rut": ctx["rut"],
        "oae": str(oae),
        "perfil": ctx["perfil"],
        "ttl_min": 15,
        "whoami_status": status,
        "verdict": verdict,
    }


def _format_json_body(body, fmt: dict):
    if isinstance(body, dict):
        out = {}
        for key, val in body.items():
            if isinstance(val, str):
                out[key] = val.format(**fmt)
            elif isinstance(val, (dict, list)):
                out[key] = _format_json_body(val, fmt)
            else:
                out[key] = val
        return out
    if isinstance(body, list):
        return [_format_json_body(item, fmt) if isinstance(item, (dict, list)) else item for item in body]
    return body


def _digit_str(val: str) -> bool:
    if not val:
        return False
    if val[0] in "+-":
        return val[1:].isdigit()
    return val.isdigit()


def _looks_int_field(key: str) -> bool:
    lowered = key.lower()
    if lowered.endswith("_id") or lowered.endswith("_mb"):
        return True
    return lowered in _INTISH_KEYS


def _coerce_json_ids(body):
    """oae_id: \"{oae}\" queda string tras format; marshmallow Int() lo rechaza."""
    if isinstance(body, dict):
        out = {}
        for key, val in body.items():
            if isinstance(val, str) and _looks_int_field(key) and _digit_str(val):
                out[key] = int(val)
            elif isinstance(val, (dict, list)):
                out[key] = _coerce_json_ids(val)
            else:
                out[key] = val
        return out
    if isinstance(body, list):
        return [_coerce_json_ids(item) for item in body]
    return body


def _redact_request_body(body):
    if isinstance(body, dict):
        out = {}
        for key, val in body.items():
            if (
                key.lower() in {"token", "jwt", "access_token", "refresh_token", "password"}
                and isinstance(val, str)
                and len(val) > 12
            ):
                out[key] = "<jwt de prueba, no se imprime>"
            else:
                out[key] = _redact_request_body(val)
        return out
    if isinstance(body, list):
        return [_redact_request_body(item) for item in body]
    return body


def _has_operate_body(body) -> bool:
    if isinstance(body, dict):
        return bool(body)
    if isinstance(body, list):
        return len(body) > 0
    return False


def _bind(probe: Probe, ctx: dict) -> Probe:
    fmt = {"rut": ctx.get("rut", ""), "oae": ctx.get("oae", ""), "perfil": ctx.get("perfil", ""), "jwt": ctx.get("jwt", "")}
    path = probe.path.format(**fmt)
    query = (probe.query or "").format(**fmt)
    body = _format_json_body(probe.json_body, fmt) if probe.json_body is not None else probe.json_body
    if body is not None:
        body = _coerce_json_ids(body)
    headers = dict(probe.extra_headers)
    if ctx.get("jwt") and probe.kind in AUTH_KINDS:
        headers.update(
            {
                "Authorization": f"Bearer {ctx['jwt']}",
                "rut": str(ctx["rut"]),
                "oae": str(ctx["oae"]),
                "perfil": str(ctx["perfil"]),
                # Sin Current-path check_permission responde 403, igual que haría con el SPA.
                "Current-path": probe.current_path or "/home",
            }
        )
    if getattr(probe, "id", "") == "ses-refresh":
        refresh = mint_refresh_token(str(ctx.get("rut") or ""))
        if refresh:
            headers["Authorization"] = f"Bearer {refresh}"
    return replace(probe, path=path, query=query, json_body=body, extra_headers=headers)


def _oae_from_whoami(body: str, fallback: str, perfil: str = "") -> str:
    """Saca oae_id del whoami. Prefiere el rol del perfil de prueba (admin=1)."""
    text = body or ""
    want = str(perfil or os.getenv("SMOKE_PERFIL") or "1")
    try:
        data = json.loads(text)
    except Exception:
        found = re.search(r'"oae_id"\s*:\s*(\d+)', text)
        return found.group(1) if found else fallback
    roles = data.get("roles") or []
    matched: list[str] = []
    first = ""
    for role in roles:
        if not isinstance(role, dict) or role.get("oae_id") is None:
            continue
        oae_id = str(role["oae_id"])
        if not first:
            first = oae_id
        perfs = role.get("perfiles") or []
        ids = [str(p.get("perfil_id")) for p in perfs if isinstance(p, dict)]
        if want in ids:
            matched.append(oae_id)
    if matched:
        return matched[0]
    return first or fallback


def json_summary(body: str) -> str:
    try:
        data = json.loads(body)
    except Exception:
        # El listado de usuarios no cabe en el recorte y json.loads falla.
        # No devolver el texto: el log del workflow imprimiría datos de personas.
        return "json-incompleto"
    if isinstance(data, dict):
        extra = []
        for key in ("Items", "items", "roles", "data"):
            if isinstance(data.get(key), list):
                extra.append(f"{key}={len(data[key])}")
        keys = ",".join(list(data.keys())[:6])
        return f"keys={keys}" + ((" " + " ".join(extra)) if extra else "")
    if isinstance(data, list):
        return f"list[{len(data)}]"
    return type(data).__name__


def _redact_json_secrets(text: str) -> str:
    try:
        data = json.loads(text)
    except Exception:
        return text
    if not isinstance(data, dict):
        return text
    for key in ("token", "access_token", "refresh_token", "client_secret"):
        if isinstance(data.get(key), str) and len(data[key]) > 12:
            data[key] = "<redacted>"
    return json.dumps(data, ensure_ascii=False)


def _fetch(
    url: str,
    method: str = "GET",
    timeout: int = 20,
    json_body: dict | None = None,
    headers: dict | None = None,
):
    data = None
    req_headers = {"Accept": "*/*"}
    if json_body is not None:
        data = json.dumps(json_body).encode("utf-8")
        req_headers["Content-Type"] = "application/json"
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=data, method=method, headers=req_headers)
    try:
        with _OPENER.open(req, timeout=timeout) as resp:
            body = resp.read(524288)
            hdrs = {k: v for k, v in resp.headers.items()}
            return resp.status, resp.headers.get("Content-Type", ""), body, hdrs
    except urllib.error.HTTPError as err:
        body = err.read(524288)
        hdrs = {k: v for k, v in (err.headers.items() if err.headers else [])}
        return err.code, err.headers.get("Content-Type", "") if err.headers else "", body, hdrs


def curl_for(url: str, method: str, json_body: dict | None, headers: dict | None) -> str:
    parts = ["curl", "-sS", "-D-", "-o", "-", "-X", method]
    hdrs = dict(headers or {})
    if json_body is not None:
        hdrs.setdefault("Content-Type", "application/json")
    if hdrs.get("Authorization", "").startswith("Bearer "):
        hdrs["Authorization"] = "Bearer <jwt de prueba, no se imprime>"
    for key, value in hdrs.items():
        parts.extend(["-H", f"{key}: {value}"])
    if json_body is not None:
        if isinstance(json_body, dict):
            safe_body = dict(json_body)
            if isinstance(safe_body.get("token"), str) and len(safe_body["token"]) > 20:
                safe_body["token"] = "<jwt de prueba, no se imprime>"
        else:
            safe_body = json_body
        parts.extend(["-d", json.dumps(safe_body, ensure_ascii=False)])
    parts.append(url)
    return " ".join(shlex.quote(p) for p in parts)


def _bases(scope: str) -> tuple[str, str]:
    if scope == "public":
        public = os.getenv("SMOKE_PUBLIC_BASE", "https://cpat.cert.digital.gob.cl").rstrip("/")
        return public, public
    api = os.getenv("SMOKE_API_INTERNAL", "http://cpat-api:8000").rstrip("/")
    front = os.getenv("SMOKE_FRONT_INTERNAL", "http://frontend").rstrip("/")
    return api, front


FOREIGN_S3 = (
    "contenidos.cpat.gob.cl",
    ".cpat.prod.dgd.cl",
    ".cpat.devel.dgd.cl",
    "cms-cpat-prod",
)

DOC_S3_PROBE_IDS = {"ses-documentos", "cnt-documentos"}


def _foreign_s3_verdict(body: str) -> str:
    low = (body or "").lower()
    if "url_file" not in low and "document_location" not in low and "s3://" not in low:
        return ""
    for marker in FOREIGN_S3:
        if marker in low:
            return (
                "url_file/document_location apunta a S3 de prod/devel ("
                + marker
                + "), no a bucket-cpat-cert"
            )
    return ""


def _preview_verdict(body: str) -> str:
    """vue-pdf no puede fetch S3. El listado debe traer url_preview same-origin."""
    text = body or ""
    if '"document_type"' not in text and "document_type" not in text:
        return ""
    if "pdf" not in text.lower() and "png" not in text.lower():
        return ""
    if "/contenidos/archivo/" in text or "url_preview" in text:
        return ""
    return "items pdf/png sin url_preview same-origin (/contenidos/archivo/<id>)"


def _json_items(body: bytes) -> list:
    try:
        data = json.loads(body.decode("utf-8", "replace") if isinstance(body, (bytes, bytearray)) else body)
    except Exception:
        return []
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        items = data.get("Items") or data.get("items")
        if isinstance(items, list):
            return items
    return []


def _norm_oae(row: dict) -> dict | None:
    if not isinstance(row, dict):
        return None
    oid = row.get("id") if row.get("id") is not None else row.get("oae_id")
    if oid is None or str(oid) == "":
        return None
    name = str(row.get("descripcion") or row.get("nombre") or "").strip()
    sigla = str(row.get("sigla") or "").strip()
    bits = [str(oid)]
    if sigla:
        bits.append(sigla)
    if name:
        bits.append(name)
    label = " · ".join(bits[:2]) if not (sigla and name) else f"{oid} · {sigla} — {name}"
    if sigla and name:
        label = f"{oid} · {sigla} — {name}"
    elif name:
        label = f"{oid} · {name}"
    else:
        label = str(oid)
    return {"id": str(oid), "label": label, "q": f"{oid} {sigla} {name}".lower()}


def _norm_perfil(row: dict) -> dict | None:
    if not isinstance(row, dict):
        return None
    pid = row.get("id") if row.get("id") is not None else row.get("perfil_id")
    if pid is None or str(pid) == "":
        return None
    name = str(row.get("etiqueta") or row.get("nombre") or row.get("descripcion") or "").strip()
    label = f"{pid} · {name}" if name else str(pid)
    return {"id": str(pid), "label": label, "q": f"{pid} {name}".lower()}


def catalog_for_operator(override: dict | None) -> dict:
    """Instituciones y perfiles reales para los combos del panel. No mintá si no hay JWT."""
    ctx = merge_ctx(override) if override and override.get("jwt") else None
    if not ctx or not ctx.get("jwt"):
        return {
            "ok": False,
            "instituciones": [],
            "perfiles": [],
            "why": "Firma el token para cargar instituciones y perfiles de cert.",
        }
    api, _ = _bases("incluster")
    headers = {
        "Authorization": f"Bearer {ctx['jwt']}",
        "rut": str(ctx.get("rut") or ""),
        "oae": str(ctx.get("oae") or ""),
        "perfil": str(ctx.get("perfil") or ""),
        "Accept": "application/json",
    }
    inst_status, _, inst_body, _ = _fetch(f"{api}/instituciones", "GET", headers=headers)
    perf_status, _, perf_body, _ = _fetch(f"{api}/perfiles", "GET", headers=headers)
    instituciones = []
    seen = set()
    for row in _json_items(inst_body):
        item = _norm_oae(row)
        if item and item["id"] not in seen:
            seen.add(item["id"])
            instituciones.append(item)
    perfiles = []
    seen_p = set()
    for row in _json_items(perf_body):
        item = _norm_perfil(row)
        if item and item["id"] not in seen_p:
            seen_p.add(item["id"])
            perfiles.append(item)
    return {
        "ok": inst_status == 200 or perf_status == 200,
        "instituciones": instituciones,
        "perfiles": perfiles,
        "instituciones_status": inst_status,
        "perfiles_status": perf_status,
        "why": "" if instituciones or perfiles else "El API no devolvió catálogo (revisa JWT y perfil admin).",
    }


def run_http_probe(probe: Probe, api: str, front: str, ctx: dict | None = None) -> dict:
    bound = _bind(probe, ctx or {})
    base = front if bound.target == "front" else api
    url = f"{base}{bound.path}{bound.query or ''}"
    headers = dict(bound.extra_headers)
    authed = bool((ctx or {}).get("jwt") and bound.kind in AUTH_KINDS)
    try:
        status, ctype, body, resp_headers = _fetch(
            url, bound.method, json_body=bound.json_body, headers=headers or None
        )
    except Exception as exc:
        row = evaluate(bound, 0, "", str(exc).encode(), authed=authed)
        row.update(
            {
                "ok": False,
                "warn": False,
                "name": bound.title,
                "detail": str(exc)[:300],
                "curl": curl_for(url, bound.method, bound.json_body, headers),
                "url": url,
                "resp_headers": {},
            }
        )
        row.update(advice_for(probe=bound, status=0, authed=authed, row=row))
        row["request_body"] = _redact_request_body(bound.json_body)
        row["non_operate"] = bound.id in NON_OPERATE_IDS
        row["query"] = bound.query or ""
        return row
    row = evaluate(bound, status, ctype, body, authed=authed, headers=resp_headers)
    full_text = body.decode("utf-8", "replace")
    snippet = _redact_json_secrets(full_text[:8000])
    if bound.kind == "session200" and status == 200:
        row["verdict"] = f"200 · {json_summary(full_text)}"
    if bound.id == "ses-whoami" and status == 200:
        row["scope_oae"] = _oae_from_whoami(
            full_text,
            (ctx or {}).get("oae") or "1",
            (ctx or {}).get("perfil") or "",
        )
    interesting = {
        k: v
        for k, v in (resp_headers or {}).items()
        if k.lower()
        in {
            "content-security-policy",
            "content-type",
            "content-length",
            "location",
            "www-authenticate",
            "x-rut",
            "x-oae",
            "x-perfil",
        }
    }
    row.update(
        {
            "name": bound.title,
            "detail": f"{status} · {row.get('verdict')}",
            "curl": curl_for(url, bound.method, bound.json_body, headers),
            "url": url,
            "body": snippet,
            "resp_headers": interesting,
        }
    )
    row.update(advice_for(probe=bound, status=status, authed=authed, row=row))
    row["authed"] = authed
    row["request_body"] = _redact_request_body(bound.json_body)
    row["non_operate"] = bound.id in NON_OPERATE_IDS
    row["query"] = bound.query or ""
    if bound.id in DOC_S3_PROBE_IDS and status == 200 and authed:
        leak = _foreign_s3_verdict(snippet)
        if leak:
            row["ok"] = False
            row["warn"] = False
            row["verdict"] = leak
            row["detail"] = leak
            row.update(advice_for(probe=bound, status=status, authed=authed, row=row))
            return row
        missing_preview = _preview_verdict(snippet)
        if missing_preview:
            row["ok"] = False
            row["warn"] = False
            row["verdict"] = missing_preview
            row["detail"] = missing_preview
            row.update(advice_for(probe=bound, status=status, authed=authed, row=row))
    return row


def _operate_ctx(probe: Probe, ctx: dict | None) -> dict:
    """GET de negocio con sesión. Escritura solo si el JSON está pensado para 400 de schema."""
    if probe.id in NON_OPERATE_IDS:
        return {}
    if probe.kind == "session200":
        return merge_ctx(ctx)
    if probe.kind in OPERATE_KINDS and probe.method in {"GET", "HEAD"}:
        return merge_ctx(ctx)
    if probe.kind == "flask400" and probe.method in {"GET", "HEAD"}:
        return merge_ctx(ctx)
    if (
        ctx
        and ctx.get("jwt")
        and probe.kind in AUTH_KINDS
        and probe.method in {"POST", "PUT", "PATCH"}
        and _has_operate_body(probe.json_body)
    ):
        return merge_ctx(ctx)
    return {}


def _as_send_auth(value):
    if value is True or value in (1, "1", "true", "True"):
        return True
    if value is False or value in (0, "0", "false", "False"):
        return False
    return None


def resolve_operate_ctx(probe: Probe, ctx: dict | None, send_auth=None) -> dict:
    """JWT hacia el API destino. NON_OPERATE nunca. send_auth fuerza o apaga el Bearer."""
    if probe.id in NON_OPERATE_IDS:
        return {}
    flag = _as_send_auth(send_auth)
    if flag is False:
        return {}
    if flag is True:
        return merge_ctx(ctx)
    return _operate_ctx(probe, ctx)


def _norm_query(raw) -> str:
    q = "" if raw is None else str(raw).strip()
    if not q:
        return ""
    return q if q.startswith("?") else "?" + q


def run_http_suite(chk: Check, scope: str, ctx: dict | None = None) -> None:
    api, front = _bases(scope)
    for probe in probes_for(scope if scope == "public" else "incluster"):
        use = {}
        if (
            ctx
            and ctx.get("jwt")
            and probe.kind in OPERATE_KINDS
            and probe.method in {"GET", "HEAD"}
            and probe.id not in NON_OPERATE_IDS
        ):
            use = ctx
        chk.add(run_http_probe(probe, api, front, use))
    if scope != "public":
        run_session_suite(chk, api, front, ctx)


def summarize_session(rows: list[dict] | None = None) -> dict:
    """Estado de la sesión de prueba. Nunca incluye el JWT (el panel es público)."""
    ficha = _ficha()
    who = next((r for r in (rows or []) if r.get("id") == "ses-whoami"), None)
    oae = (who or {}).get("scope_oae") or ficha["oae"]
    if who and who.get("body") and not (who or {}).get("scope_oae"):
        oae = _oae_from_whoami(who.get("body") or "", oae, ficha["perfil"])
    status = who.get("status") if who else None
    who_ok = status == 200
    secret_present = bool(os.getenv("JWT_SECRET_KEY"))
    if not secret_present:
        verdict = "Falta JWT_SECRET_KEY en el pod smoke. Sin secret no se firma la sesión."
    elif who_ok:
        verdict = (
            f"Whoami 200 · RUT {ficha['rut']} · institución {oae} · perfil {ficha['perfil']}. "
            "El JWT vive en el campo de arriba (este navegador, 15 min). "
            "En Puerta, un 401 de candado no invalida esa firma: esa fila no envía el token."
        )
    elif who:
        verdict = (
            f"Se firmó el JWT pero GET /usuarios/{ficha['rut']} respondió {status}. "
            f"{who.get('verdict') or who.get('detail') or ''}"
        )
    else:
        verdict = "Hay secret. Firma el token arriba; queda en el campo hasta que venza."
    return {
        "secret_present": secret_present,
        "minted": secret_present,
        "rut": ficha["rut"],
        "perfil": ficha["perfil"],
        "oae": oae,
        "ttl_min": 15,
        "whoami_status": status,
        "whoami_ok": who_ok,
        "verdict": verdict,
        "token_printed": False,
    }


def run_session_suite(chk: Check, api: str, front: str, ctx: dict | None = None) -> None:
    ctx = merge_ctx(ctx)
    if not ctx["jwt"]:
        chk.add(
            {
                "ok": False,
                "warn": False,
                "id": "ses-mint",
                "group": "Sesión · el negocio opera",
                "name": "JWT de prueba",
                "title": "JWT de prueba",
                "detail": "Falta JWT_SECRET_KEY en el pod smoke",
                "verdict": "Sin secret no se puede firmar un token igual al del API.",
                "flow": "El smoke firma un access token con el mismo JWT_SECRET_KEY que gunicorn.",
                "why": "Hay que interpolar JWT_SECRET_KEY en values-cpat-smoke-cert.yaml.",
            }
        )
        return
    for probe in SESSION_PROBES:
        if probe.id == "ses-whoami":
            who = run_http_probe(probe, api, front, ctx)
            chk.add(who)
            if who.get("status") == 200:
                ctx["oae"] = who.get("scope_oae") or _oae_from_whoami(
                    who.get("body") or "", ctx["oae"], ctx["perfil"]
                )
            continue
        chk.add(run_http_probe(probe, api, front, ctx))


def _is_transport_timeout(row: dict) -> bool:
    """Urllib no recibió status. Un 4xx/5xx no se reintenta."""
    if row.get("ok"):
        return False
    if row.get("status") not in (0, None):
        return False
    text = f"{row.get('detail') or ''} {row.get('verdict') or ''}".lower()
    return "timed out" in text or "timeout" in text


def _probe_for_tutorial(probe: Probe, api: str, front: str, ctx: dict) -> dict:
    """El primer request de un worker gunicorn a veces no vuelve (lock de trazas).

    Los pasos siguientes del mismo proceso sí responden. Reintentar solo el
    timeout, no un 401 o un 500.
    """
    row = run_http_probe(probe, api, front, ctx)
    for attempt in (2, 3):
        if not _is_transport_timeout(row):
            break
        print(f"RETRY  {probe.title}  sin respuesta, intento {attempt}/3", flush=True)
        time.sleep(5)
        row = run_http_probe(probe, api, front, ctx)
    return row


def execute_tutorial(ctx: dict | None = None) -> Check:
    """Guía corta: health, SPA, sesión, home, usuarios, transacciones, reportes, refresh."""
    chk = Check()
    api, front = _bases("incluster")
    ctx = merge_ctx(ctx)
    if not ctx["jwt"]:
        chk.add(
            {
                "ok": False,
                "warn": False,
                "id": "ses-whoami",
                "group": "Guía",
                "name": "Crear sesión de prueba",
                "title": "Crear sesión de prueba",
                "detail": "Falta JWT_SECRET_KEY en el pod smoke",
                "verdict": "Sin secret no se firma el JWT de prueba.",
                "flow": TUTORIAL_STEPS[2]["do"],
                "why": TUTORIAL_STEPS[2]["ok"],
            }
        )
    for step in TUTORIAL_STEPS:
        probe = probe_by_id(step["id"])
        if probe is None:
            continue
        if probe.id == "ses-whoami" and not ctx["jwt"]:
            continue
        call_ctx = ctx if probe.kind == "session200" else {}
        row = _probe_for_tutorial(probe, api, front, call_ctx)
        chk.add(row)
        if probe.id == "ses-whoami" and row.get("status") == 200:
            ctx["oae"] = row.get("scope_oae") or _oae_from_whoami(
                row.get("body") or "", ctx["oae"], ctx["perfil"]
            )
    return chk


def run_redis(chk: Check) -> None:
    host = os.getenv("REDIS_HOST", "redis")
    port = int(os.getenv("REDIS_PORT") or "6379")

    def _ping() -> str:
        import redis

        conn = redis.Redis(host=host, port=port, socket_timeout=5)
        if conn.ping() is not True:
            raise RuntimeError("PING no PONG")
        return f"{host}:{port}"

    chk.run(
        "Redis PING",
        _ping,
        group="Redis y workers",
        id="infra-redis",
        flow="Los cuatro workers RQ y el API comparten este Redis.",
        why="Sin PONG no hay colas ni cache de documentos.",
        method="PING",
        path=f"{host}:{port}",
    )

    def _queues() -> str:
        import redis

        conn = redis.Redis(host=host, port=port, socket_timeout=5)
        lengths = []
        for q in QUEUES:
            lengths.append(f"{q}={conn.llen(f'rq:queue:{q}')}")
        workers = conn.keys("rq:worker:*")
        if len(workers) < WORKER_MIN:
            raise RuntimeError(f"workers={len(workers)}<{WORKER_MIN} " + " ".join(lengths))
        return f"workers={len(workers)} " + " ".join(lengths)

    chk.run(
        "Workers RQ y colas",
        _queues,
        group="Redis y workers",
        id="infra-workers",
        flow="administracion_process, auditoria, rnt_integracion, reportes. Misma imagen cpat-cert-api.",
        why="Tiene que haber al menos 4 workers RQ registrados.",
        method="KEYS",
        path="rq:worker:*",
    )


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

    chk.run(
        "IRSA S3",
        _creds,
        group="S3 e identidad",
        id="infra-sts",
        flow="ServiceAccount cpat-api asume el rol cpat-cert-api-s3. API, workers y este smoke reusan la SA.",
        why="Sin eso boto3 falla con NoCredentialsError en cargas y plantillas.",
        method="STS",
        path="GetCallerIdentity",
    )

    def _prefixes() -> str:
        import boto3

        s3 = boto3.client("s3", region_name=region)
        resp = s3.list_objects_v2(Bucket=bucket, Delimiter="/")
        found = {p["Prefix"].rstrip("/") for p in resp.get("CommonPrefixes") or []}
        missing = [p for p in S3_PREFIXES if p not in found]
        if missing:
            raise RuntimeError(f"faltan prefijos {missing} hay={sorted(found)}")
        return ",".join(sorted(found))

    chk.run(
        "Prefijos del bucket",
        _prefixes,
        group="S3 e identidad",
        id="infra-s3-prefix",
        flow="Un bucket bucket-cpat-cert. Devel tenía varios.",
        why="cargas documentos errores plantillas reports transacciones versiones",
        method="S3",
        path=bucket,
    )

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

    chk.run(
        "Canario put/get/delete",
        _canary,
        group="S3 e identidad",
        id="infra-s3-canary",
        flow="Escribe _smoke/<uuid>.txt y lo borra. No deja basura.",
        why="Put+Get+Delete con el rol IRSA.",
        method="S3",
        path="_smoke/",
    )


def execute_suite(*, public_only: bool, ctx: dict | None = None) -> Check:
    chk = Check()
    print("cpat-cert smoke", flush=True)
    if public_only:
        run_http_suite(chk, "public")
    else:
        run_http_suite(chk, "incluster", ctx)
        run_redis(chk)
        run_s3(chk)
    print(
        json.dumps(
            {
                "passed": len(chk.passed),
                "warned": len(chk.warned),
                "failed": len(chk.failed),
            }
        ),
        flush=True,
    )
    return chk


def execute_one(
    probe_id: str,
    ctx: dict | None = None,
    json_override=_UNSET,
    send_auth=_UNSET,
    query_override=_UNSET,
) -> dict:
    probe = probe_by_id(probe_id)
    if probe is None:
        return {
            "ok": False,
            "id": probe_id,
            "verdict": "probe desconocido",
            "fundamento": f"No hay una prueba con id «{probe_id}».",
            "fix": "Usa el botón Probar de una fila del panel, no un id inventado.",
        }
    if json_override is not _UNSET:
        probe = replace(probe, json_body=json_override)
    if query_override is not _UNSET:
        probe = replace(probe, query=_norm_query(query_override))
    api, front = _bases("incluster")
    bound = resolve_operate_ctx(
        probe,
        ctx,
        None if send_auth is _UNSET else send_auth,
    )
    if probe.kind == "session200":
        prev = ((_LAST or {}).get("session") or {}).get("oae")
        if prev and not (ctx or {}).get("oae"):
            bound["oae"] = str(prev)
    return run_http_probe(probe, api, front, bound)


def execute_tab(tab: str, ctx: dict | None = None) -> Check:
    chk = Check()
    tab = (tab or "").strip().lower().replace("sesión", "sesion")
    api, front = _bases("incluster")
    if tab not in _TAB_IDS:
        chk.add(
            {
                "ok": False,
                "name": tab,
                "title": tab,
                "verdict": "pestaña desconocida",
                "fundamento": f"No hay corrida para «{tab}».",
                "fix": "Usa puerta, negocio, infra, sesion o guia.",
            }
        )
        return chk
    if tab == "guia":
        return execute_tutorial(ctx)
    if tab == "sesion":
        chk.add(execute_one("ses-whoami", ctx))
        return chk
    if tab == "infra":
        run_redis(chk)
        run_s3(chk)
        return chk
    if tab == "negocio":
        run_session_suite(chk, api, front, ctx)
        return chk
    bound = merge_ctx(ctx)
    for probe in HTTP_PROBES:
        if tab_for(probe) != "puerta":
            continue
        use = bound if (
            probe.kind in OPERATE_KINDS
            and probe.method in {"GET", "HEAD"}
            and probe.id not in NON_OPERATE_IDS
        ) else {}
        chk.add(run_http_probe(probe, api, front, use))
    return chk


def _store(chk: Check, elapsed_s: float) -> dict:
    global _LAST
    payload = {
        "when": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "elapsed_s": round(elapsed_s, 1),
        "passed": len(chk.passed),
        "warned": len(chk.warned),
        "failed": len(chk.failed),
        "ok": not chk.failed,
        "rows": chk.rows,
        "session": summarize_session(chk.rows),
        "expected": ((_LAST or {}).get("expected") or expected_count("all") or len(chk.rows)),
        "meter_scope": ((_LAST or {}).get("meter_scope") or "all"),
    }
    with _LOCK:
        _LAST = payload
    return payload


def _upsert_row(row: dict) -> dict:
    global _LAST
    with _LOCK:
        if not _LAST:
            _LAST = _empty_payload(1)
        rows = list(_LAST.get("rows") or [])
        rid = row.get("id") or row.get("name")
        replaced = False
        if rid:
            for i, old in enumerate(rows):
                if (old.get("id") or old.get("name")) == rid:
                    rows[i] = row
                    replaced = True
                    break
        if not replaced:
            rows.append(row)
        failed = [r for r in rows if not r.get("ok")]
        warned = [r for r in rows if r.get("ok") and r.get("warn")]
        passed = [r for r in rows if r.get("ok") and not r.get("warn")]
        elapsed = round(time.time() - _STARTED, 1) if _STARTED else _LAST.get("elapsed_s")
        _LAST = {
            **_LAST,
            "rows": rows,
            "passed": len(passed),
            "warned": len(warned),
            "failed": len(failed),
            "ok": not failed,
            "when": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            "session": summarize_session(rows),
            "elapsed_s": elapsed,
            "expected": _LAST.get("expected") or len(rows),
        }
        return _LAST


def run_and_store(ctx: dict | None = None, focus: str | None = None, claimed: bool = False) -> dict:
    if not claimed:
        if not _set_running(True, focus or "#guia"):
            return _LAST or {}
        _reset_live(expected_count("all"), "all")
    try:
        started = time.time()
        chk = execute_suite(public_only=False, ctx=ctx)
        return _store(chk, time.time() - started)
    finally:
        _set_running(False)


def run_tab_and_store(tab: str, ctx: dict | None = None, claimed: bool = False) -> dict:
    tab = (tab or "").strip().lower().replace("sesión", "sesion")
    focus = "#" + (tab if tab in _TAB_IDS else "guia")
    if not claimed:
        if not _set_running(True, focus):
            return _LAST or {}
        _prepare_scope_run(tab if tab in _TAB_IDS else "guia")
    try:
        started = time.time()
        chk = execute_tab(tab, ctx)
        if _LAST:
            with _LOCK:
                _LAST["elapsed_s"] = round(time.time() - started, 1)
            return _LAST
        return _store(chk, time.time() - started)
    finally:
        _set_running(False)


def run_tutorial_and_store(ctx: dict | None = None, claimed: bool = False) -> dict:
    if not claimed:
        if not _set_running(True, "#guia"):
            return _LAST or {}
        _prepare_scope_run("guia")
    try:
        started = time.time()
        chk = execute_tutorial(ctx)
        if _LAST:
            with _LOCK:
                _LAST["elapsed_s"] = round(time.time() - started, 1)
            return _LAST
        return _store(chk, time.time() - started)
    finally:
        _set_running(False)


def spawn_run(ctx: dict | None = None, focus: str | None = None) -> bool:
    if not _set_running(True, focus or "#guia"):
        return False
    _reset_live(expected_count("all"), "all")
    threading.Thread(
        target=run_and_store,
        kwargs={"ctx": ctx, "focus": focus or "#guia", "claimed": True},
        daemon=True,
    ).start()
    return True


def spawn_tab(tab: str, ctx: dict | None = None) -> bool:
    tab = (tab or "").strip().lower().replace("sesión", "sesion")
    focus = "#" + (tab if tab in _TAB_IDS else "guia")
    if not _set_running(True, focus):
        return False
    _prepare_scope_run(tab if tab in _TAB_IDS else "guia")
    threading.Thread(
        target=run_tab_and_store,
        kwargs={"tab": tab, "ctx": ctx, "claimed": True},
        daemon=True,
    ).start()
    return True


def spawn_tutorial(ctx: dict | None = None) -> bool:
    if not _set_running(True, "#guia"):
        return False
    _prepare_scope_run("guia")
    threading.Thread(
        target=run_tutorial_and_store,
        kwargs={"ctx": ctx, "claimed": True},
        daemon=True,
    ).start()
    return True


def _consume_json_payload(handler) -> dict:
    length = int(handler.headers.get("Content-Length") or "0")
    if not length:
        return {}
    raw = handler.rfile.read(length)
    try:
        data = json.loads(raw.decode("utf-8") or "{}")
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def _page(result: dict | None) -> bytes:
    return render_page(result, _RUNNING, focus=_FOCUS)


def _view_bytes() -> bytes:
    return json.dumps(view_payload(_LAST, _RUNNING, _FOCUS), ensure_ascii=False).encode()


def _json_payload() -> bytes:
    data = dict(_LAST or {"ok": False, "rows": []})
    data["running"] = _RUNNING
    data.setdefault("expected", expected_count("all") if data.get("rows") else 0)
    return json.dumps(data, ensure_ascii=False, indent=2).encode()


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

    def do_HEAD(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        if path in ("/health", "/ready", "/_smoke/health"):
            body = json.dumps({"status": "ok", "app": "cpat-smoke"}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            return
        page = _page(_LAST)
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(page)))
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        if path in ("/health", "/ready", "/_smoke/health"):
            self._send(200, json.dumps({"status": "ok", "app": "cpat-smoke"}).encode(), "application/json")
            return
        if path in ("/_smoke.json", "/_smoke/json"):
            self._send(200, _json_payload(), "application/json; charset=utf-8")
            return
        if path in ("/_smoke/view.json", "/_smoke/view"):
            self._send(200, _view_bytes(), "application/json; charset=utf-8")
            return
        if path in ("/_smoke/sesion.json", "/_smoke/session.json"):
            rows = (_LAST or {}).get("rows") or []
            self._send(
                200,
                json.dumps(summarize_session(rows), ensure_ascii=False, indent=2).encode(),
                "application/json; charset=utf-8",
            )
            return
        if path in ("/_smoke/catalog.json", "/_smoke/catalog"):
            payload = catalog_for_operator(ctx_from_headers(self.headers))
            self._send(
                200,
                json.dumps(payload, ensure_ascii=False).encode(),
                "application/json; charset=utf-8",
            )
            return
        if path.startswith("/_smoke/probe/"):
            probe_id = path.rsplit("/", 1)[-1]
            if probe_id.endswith(".json"):
                probe_id = probe_id[: -len(".json")]
            row = execute_one(probe_id, ctx_from_headers(self.headers))
            _upsert_row(row)
            self._send(
                200,
                json.dumps(row, ensure_ascii=False, indent=2).encode(),
                "application/json; charset=utf-8",
            )
            return
        if path in ("/", "/_smoke"):
            qs = parse_qs(parsed.query)
            if qs.get("run") == ["1"]:
                spawn_run(ctx_from_headers(self.headers), "#guia")
                self.send_response(303)
                self.send_header("Location", "/_smoke")
                self.end_headers()
                return
            if qs.get("guia") == ["1"]:
                spawn_tutorial(ctx_from_headers(self.headers))
                self.send_response(303)
                self.send_header("Location", "/_smoke#guia")
                self.end_headers()
                return
            if qs.get("sesion") == ["1"]:
                _prepare_scope_run("sesion")
                row = execute_one("ses-whoami", ctx_from_headers(self.headers))
                _upsert_row(row)
                self.send_response(303)
                self.send_header("Location", "/_smoke#sesion")
                self.end_headers()
                return
            if qs.get("check"):
                probe_id = qs["check"][0]
                row = execute_one(probe_id, ctx_from_headers(self.headers))
                _upsert_row(row)
                if qs.get("format") == ["json"]:
                    self._send(
                        200,
                        json.dumps(row, ensure_ascii=False, indent=2).encode(),
                        "application/json; charset=utf-8",
                    )
                    return
                loc = "/_smoke#probe-" + probe_id
                self.send_response(303)
                self.send_header("Location", loc)
                self.end_headers()
                return
            self._send(200, _page(_LAST), "text/html; charset=utf-8")
            return
        self._send(404, b'{"status":"not found"}', "application/json")

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        posted = _consume_json_payload(self)
        ctx = ctx_from_headers(self.headers)
        if path == "/_smoke/token.json":
            payload = issue_operator_token(ctx)
            self._send(
                200,
                json.dumps(payload, ensure_ascii=False).encode(),
                "application/json; charset=utf-8",
            )
            return
        if path in ("/_smoke/guia", "/_smoke/guia.json"):
            spawn_tutorial(ctx)
            if path.endswith(".json"):
                self._send(202, json.dumps({"running": True, "ok": True}, ensure_ascii=False).encode(), "application/json; charset=utf-8")
                return
            self.send_response(303)
            self.send_header("Location", "/_smoke#guia")
            self.end_headers()
            return
        if path in ("/_smoke/run", "/_smoke/run.json"):
            spawn_run(ctx, "#guia")
            if path.endswith(".json"):
                self._send(202, json.dumps({"running": True, "ok": True}, ensure_ascii=False).encode(), "application/json; charset=utf-8")
                return
            self.send_response(303)
            self.send_header("Location", "/_smoke")
            self.end_headers()
            return
        if path.startswith("/_smoke/tab/"):
            rest = path.split("/_smoke/tab/", 1)[-1]
            tab = rest[: -len(".json")] if rest.endswith(".json") else rest
            spawn_tab(tab, ctx)
            if path.endswith(".json"):
                self._send(202, json.dumps({"running": True, "ok": True, "tab": tab}, ensure_ascii=False).encode(), "application/json; charset=utf-8")
                return
            self.send_response(303)
            self.send_header("Location", "/_smoke#" + (tab or "guia").replace("sesión", "sesion"))
            self.end_headers()
            return
        if path in ("/_smoke/sesion", "/_smoke/sesion.json"):
            _prepare_scope_run("sesion")
            row = execute_one("ses-whoami", ctx)
            payload = _upsert_row(row)
            if path.endswith(".json"):
                self._send(200, json.dumps(row, ensure_ascii=False).encode(), "application/json; charset=utf-8")
                return
            self.send_response(303)
            self.send_header("Location", "/_smoke#sesion")
            self.end_headers()
            return
        if path.startswith("/_smoke/probe/"):
            probe_id = path.rsplit("/", 1)[-1]
            if probe_id.endswith(".json"):
                probe_id = probe_id[: -len(".json")]
            override = posted["json_body"] if "json_body" in posted else _UNSET
            send_auth = posted["send_auth"] if "send_auth" in posted else _UNSET
            query = posted["query"] if "query" in posted else _UNSET
            extra = posted.get("headers")
            if isinstance(extra, dict):
                merged = dict(ctx or {})
                for key in ("rut", "oae", "perfil"):
                    val = extra.get(key)
                    if val not in (None, ""):
                        merged[key] = str(val)
                ctx = merge_ctx(merged)
            row = execute_one(
                probe_id,
                ctx,
                json_override=override,
                send_auth=send_auth,
                query_override=query,
            )
            _upsert_row(row)
            self._send(
                200,
                json.dumps(row, ensure_ascii=False, indent=2).encode(),
                "application/json; charset=utf-8",
            )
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
    parser.add_argument("--guia", action="store_true", help="Solo la guía de 8 pasos")
    args = parser.parse_args(argv)
    if args.idle:
        idle()
        return 0
    if args.guia:
        chk = execute_tutorial()
        return 1 if chk.failed else 0
    chk = execute_suite(public_only=args.public_only)
    return 1 if chk.failed else 0


if __name__ == "__main__":
    sys.exit(main())
