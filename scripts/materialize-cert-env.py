#!/usr/bin/env python3
"""Rellena .env.cert.local y el inventario GH (gitignored) sin imprimir secretos."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GH_ENV = ROOT / ".github" / "github-env-cpat-api-cert.env"
CERT_LOCAL = ROOT / ".env.cert.local"
EXAMPLE = ROOT / ".env.example"

SECRET_APP = "rds-cpat-cert/user=app_cpat_cert"
PROFILE = os.environ.get("AWS_PROFILE", "ctw_cpat_cert")
REGION = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION") or "us-west-2"


def _run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=False, capture_output=True, text=True)


def sm_secret(name: str) -> dict:
    proc = _run(
        [
            "aws",
            "secretsmanager",
            "get-secret-value",
            "--secret-id",
            name,
            "--profile",
            PROFILE,
            "--region",
            REGION,
            "--query",
            "SecretString",
            "--output",
            "text",
        ]
    )
    if proc.returncode != 0:
        print(f"SM {name}: no se pudo leer (SSO/VPN?).", file=sys.stderr)
        return {}
    try:
        data = json.loads(proc.stdout.strip() or "{}")
    except json.JSONDecodeError:
        print(f"SM {name}: JSON inválido.", file=sys.stderr)
        return {}
    if not isinstance(data, dict):
        return {}
    return data


def kubectl_cm_env() -> dict:
    proc = _run(
        [
            "kubectl",
            "-n",
            "cpat-cert",
            "get",
            "cm",
            "cpat-api",
            "-o",
            "json",
        ]
    )
    if proc.returncode != 0:
        print("kubectl: sin ConfigMap cpat-api (kubeconfig/SSO).", file=sys.stderr)
        return {}
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {}
    data = payload.get("data") or {}
    return {str(k): str(v) for k, v in data.items()}


def upsert_env(path: Path, updates: dict[str, str], header: str | None = None) -> None:
    existing: dict[str, str] = {}
    order: list[str] = []
    comments: list[str] = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line or line.lstrip().startswith("#") or "=" not in line:
                comments.append(line)
                continue
            key, _, val = line.partition("=")
            existing[key] = val
            order.append(key)
    for key, val in updates.items():
        if not val:
            continue
        if key not in existing:
            order.append(key)
        existing[key] = val
    lines = []
    if header:
        lines.append(header.rstrip() + "\n")
    if path.exists() and comments and not header:
        # Preserve original file; rewrite keys in place.
        text = path.read_text(encoding="utf-8")
        out_lines = []
        seen = set()
        for line in text.splitlines():
            if line and not line.lstrip().startswith("#") and "=" in line:
                key, _, _ = line.partition("=")
                if key in updates and updates[key]:
                    out_lines.append(f"{key}={updates[key]}")
                    seen.add(key)
                    continue
            out_lines.append(line)
        for key, val in updates.items():
            if val and key not in seen:
                out_lines.append(f"{key}={val}")
        path.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
        return
    for key in order:
        lines.append(f"{key}={existing[key]}\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(lines), encoding="utf-8")


def main() -> int:
    app = sm_secret(SECRET_APP)
    db_pass = str(app.get("password") or "")
    db_user = str(app.get("username") or "app_cpat_cert")
    db_host = str(app.get("host") or "rds-cpat-cert.cvkeeokq0jg3.us-west-2.rds.amazonaws.com")
    db_name = str(app.get("database") or "cpat")
    db_port = str(app.get("port") or "5432")
    cm = kubectl_cm_env()

    filled = []
    gh_updates = {
        "DB_HOST": db_host,
        "DB_PORT": db_port,
        "DB_USER": db_user,
        "DB_DATABASE": db_name,
        "AWS_REGION": REGION,
    }
    if db_pass:
        gh_updates["DB_PASS"] = db_pass
        filled.append("DB_PASS(SM)")
    for key in (
        "JWT_SECRET_KEY",
        "CLAVE_UNICA_CLIENT_ID",
        "CLAVE_UNICA_CLIENT_SECRET",
        "CU_CLIENT_ID",
        "CU_CLIENT_SECRET",
    ):
        if cm.get(key):
            gh_updates[key] = cm[key]
            filled.append(f"{key}(cm)")

    if GH_ENV.exists():
        upsert_env(GH_ENV, gh_updates)
    else:
        print(f"No existe {GH_ENV}; se omite inventario GH.", file=sys.stderr)

    cert_lines = []
    if EXAMPLE.exists():
        cert_lines.append(
            "# LOCAL ONLY · overlay laptop → RDS cert. Generado por scripts/materialize-cert-env.py\n"
            "# No commitear. Tutorial: docs/local-env.md\n\n"
        )
    updates_local = {
        "ENVIRONMENT": "cert",
        "FORCE_HTTPS": "false",
        "AWS_PROFILE": PROFILE,
        "AWS_REGION": REGION,
        "AWS_SDK_LOAD_CONFIG": "1",
        "DB_HOST": db_host,
        "DB_PORT": db_port,
        "DB_USER": db_user,
        "DB_DATABASE": db_name,
        "DB_TARGET_SESSION_ATTRS": "primary",
        "REDIS_HOST": "127.0.0.1",
        "REDIS_PORT": "6380",
        "REDIS_URL": "redis://127.0.0.1:6380/0",
        "S3_UPLOAD_BUCKET": "bucket-cpat-cert",
        "S3_UPLOAD_BUCKET_PA": "bucket-cpat-cert",
        "S3_UPLOAD_BUCKET_CARACTERIZACION": "bucket-cpat-cert",
        "S3_BUCKET_NAME": "bucket-cpat-cert",
        "S3_BUCKET_REPORTS": "bucket-cpat-cert",
        "S3_REPORTS_BUCKET": "bucket-cpat-cert",
        "S3_BUCKET_TRANSACCIONES": "bucket-cpat-cert",
        "S3_BUCKET_PREFIX": "documentos",
        "S3_UPLOAD_PATH_PA": "respaldos",
        "DOMAIN_API": "https://cpat.cert.digital.gob.cl",
        "BASE_URL": "https://cpat.cert.digital.gob.cl",
        "REDIRECT": "https://cpat.cert.digital.gob.cl/callback/claveunica",
        "REDIRECT_URL": "https://cpat.cert.digital.gob.cl/callback/claveunica",
        "CLAVE_UNICA_REDIRECT_URI": "https://cpat.cert.digital.gob.cl/callback/claveunica",
        "CLAVE_UNICA_AUTH_ENDPOINT": "https://accounts.claveunica.gob.cl/openid/authorize",
        "CLAVEUNICA_AUTH_ENDPOINT": "https://accounts.claveunica.gob.cl/openid/authorize",
        "CLAVE_UNICA_OPENID_TOKEN": "https://accounts.claveunica.gob.cl/openid/token/",
        "CLAVE_UNICA_TOKEN_URL": "https://accounts.claveunica.gob.cl/openid/token",
        "CLAVE_UNICA_OPENID_USER_INFO": "https://accounts.claveunica.gob.cl/openid/userinfo/",
        "CLAVE_UNICA_USERINFO_URL": "https://accounts.claveunica.gob.cl/openid/userinfo/",
        "REPORT_JOB_TIMEOUT": "1800",
        "REPORT_JOB_TIMEOUT_HEAVY": "3600",
        "TIME_ZONE": "America/Santiago",
        "LOG_CONFIG": "/opt/cpat/cpat_api/modules/transaccion/config/log_config.yaml",
        "PYTHONPATH": "/opt/cpat",
        "CARACTERIZACION_URL": "http://127.0.0.1:8010/caracterizacion/verificar-registros",
        "CONTENIDOS_URL": "http://127.0.0.1:8010",
        "TRANSACCIONES_URL": "http://127.0.0.1:8010",
        "REPORTES_URL": "http://127.0.0.1:8010",
        "PERIODOS_SRV_URL": "http://127.0.0.1:8010/estado-periodo",
        "PERIODS_SRV_URL": "http://127.0.0.1:8010/estado-periodo",
        "CPAT_TRX_ELIMINAR_ARCHIVO": "http://127.0.0.1:8010/transacciones/archivo",
    }
    if db_pass:
        updates_local["DB_PASS"] = db_pass
        updates_local["DB_PASSWORD"] = db_pass
    for key in (
        "JWT_SECRET_KEY",
        "CLAVE_UNICA_CLIENT_ID",
        "CLAVE_UNICA_CLIENT_SECRET",
        "CU_CLIENT_ID",
        "CU_CLIENT_SECRET",
    ):
        if cm.get(key):
            updates_local[key] = cm[key]

    if CERT_LOCAL.exists():
        upsert_env(CERT_LOCAL, updates_local)
    else:
        body = [
            "# LOCAL ONLY · overlay laptop → RDS cert. No commitear.\n",
            "# Tutorial: docs/local-env.md\n\n",
        ]
        for key, val in updates_local.items():
            body.append(f"{key}={val}\n")
        CERT_LOCAL.write_text("".join(body), encoding="utf-8")

    print("Listo.")
    print(f"  inventario GH: {GH_ENV if GH_ENV.exists() else '(no existía)'}")
    print(f"  overlay cert:  {CERT_LOCAL}")
    print("  rellenado: " + (", ".join(filled) if filled else "solo hosts/S3 (faltó SM o kubectl)"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
