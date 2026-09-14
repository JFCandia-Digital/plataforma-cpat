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
GH_LOCAL = ROOT / ".github" / "github-env-cpat-api-local.env"
CERT_LOCAL = ROOT / ".env.cert.local"
EXAMPLE = ROOT / ".env.example"

SECRET_APP = "rds-cpat-cert/user=app_cpat_cert"
SECRET_LOCAL_S3 = "cpat-cert/local-s3"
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


def write_compose_local_env(s3: dict) -> bool:
    """Inventario compose (gitignored), gemelo del github-env de cert."""
    key_id = str(s3.get("aws_access_key_id") or "")
    key_secret = str(s3.get("aws_secret_access_key") or "")
    body = """# =============================================================================
# LOCAL ONLY · no commitear (está en .gitignore: .github/github-env-*.env).
# Gemelo de github-env-cpat-api-cert.env, valores para docker compose en el laptop.
#
# Uso:
#   cp .github/github-env-cpat-api-local.env .env
#   docker compose up --build
#   docker compose --profile workers up
#
# API: http://localhost:8010   Front: API_* → ese host   Login: POST /auth/local
# Tutorial: docs/local-env.md
#
# S3: usuario IAM cpat-cert-local-s3 (solo bucket-cpat-cert). Keys también en
# SM cpat-cert/local-s3. Regenerar: python3 scripts/materialize-cert-env.py
# No subir este archivo a git, Slack ni tickets.
# =============================================================================

# --- [LOCAL] AWS / S3 (compose no usa IRSA; boto toma estas keys) ---
AWS_ACCOUNT_ID=058264289404
AWS_REGION=us-west-2
AWS_DEFAULT_REGION=us-west-2
# Sin AWS_PROFILE: el compañero no necesita SSO. Las keys bastan.
AWS_ACCESS_KEY_ID=__AWS_ACCESS_KEY_ID__
AWS_SECRET_ACCESS_KEY=__AWS_SECRET_ACCESS_KEY__

# Prefijos vivos en bucket-cpat-cert:
#   cargas/ documentos/ errores/ plantillas/ reports/ transacciones/ versiones/
S3_UPLOAD_BUCKET=bucket-cpat-cert
S3_UPLOAD_BUCKET_PA=bucket-cpat-cert
S3_UPLOAD_BUCKET_CARACTERIZACION=bucket-cpat-cert
S3_BUCKET_NAME=bucket-cpat-cert
S3_BUCKET_REPORTS=bucket-cpat-cert
S3_REPORTS_BUCKET=bucket-cpat-cert
S3_BUCKET_TRANSACCIONES=bucket-cpat-cert
S3_BUCKET_PREFIX=documentos
S3_UPLOAD_PATH_PA=respaldos

# --- [LOCAL] no aplican en compose (solo cert/Helm) ---
# REPOSITORY=cpat-cert-api
# CLUSTER_NAME=eks-cpat-cert-2026
# NAMESPACE=cpat-cert
# INGRESS_CLASS_NAME=cpat-cert-external
# ALB_INGRESS_SCHEME=internet-facing
# ALB_INGRESS_GROUP_NAME=cpat-cert
# API_INGRESS_HOST=cpat.cert.digital.gob.cl
# API_INGRESS_ACM_CERT=
# ROUTE53_HOSTED_ZONE_ID=

# --- [LOCAL] postgres de docker-compose (NO es RDS cert) ---
DB_HOST=cpat-postgres
DB_PORT=5432
DB_USER=cpat
DB_DATABASE=cpat
DB_TARGET_SESSION_ATTRS=primary
DB_PASS=cpat_local
DB_PASSWORD=cpat_local

# --- [LOCAL] JWT (no uses el de cert en el laptop) ---
JWT_SECRET_KEY=dev-local

# ClaveÚnica: en local el login es POST /auth/local. Dejar vacío salvo callback real
# contra accounts.claveunica con redirect http://localhost:3000/callback/claveunica
CLAVE_UNICA_CLIENT_ID=
CLAVE_UNICA_CLIENT_SECRET=
CU_CLIENT_ID=
CU_CLIENT_SECRET=

# =============================================================================
# Runtime compose (mismos nombres que Helm cert, hosts de la red Docker)
# =============================================================================

# --- runtime ---
ENVIRONMENT=local
FORCE_HTTPS=false
TIME_ZONE=America/Santiago
DATE_TIME_FORMAT=%Y-%m-%d %H:%M:%S
TIME_FORMAT=%H:%M:%S
LOG_CONFIG=/opt/cpat/cpat_api/modules/transaccion/config/log_config.yaml
PYTHONPATH=/opt/cpat
TARGET_SCHEMA=cpat
SW_AGENT_NAME=cpat-api-local
WEB_CONCURRENCY=2
GUNICORN_TIMEOUT=180
REPORT_JOB_TIMEOUT=1800
REPORT_JOB_TIMEOUT_HEAVY=3600

# --- redis (servicio cpat-redis; el host publica 6380) ---
REDIS_HOST=cpat-redis
REDIS_PORT=6379
REDIS_URL=redis://cpat-redis:6379/0

# --- ClaveUnica URLs (por si prueban callback; el compose no las necesita) ---
REDIRECT=http://localhost:3000/callback/claveunica
REDIRECT_URL=http://localhost:3000/callback/claveunica
CLAVE_UNICA_REDIRECT_URI=http://localhost:3000/callback/claveunica
CLAVE_UNICA_AUTH_ENDPOINT=https://accounts.claveunica.gob.cl/openid/authorize
CLAVEUNICA_AUTH_ENDPOINT=https://accounts.claveunica.gob.cl/openid/authorize
CLAVE_UNICA_OPENID_TOKEN=https://accounts.claveunica.gob.cl/openid/token/
CLAVE_UNICA_TOKEN_URL=https://accounts.claveunica.gob.cl/openid/token
CLAVE_UNICA_OPENID_USER_INFO=https://accounts.claveunica.gob.cl/openid/userinfo/
CLAVE_UNICA_USERINFO_URL=https://accounts.claveunica.gob.cl/openid/userinfo/

# --- URLs internas entre contenedores (el front local apunta a :8010) ---
DOMAIN_API=http://cpat-api:8000
BASE_URL=http://localhost:8010
CARACTERIZACION_URL=http://cpat-api:8000/caracterizacion/verificar-registros
CONTENIDOS_URL=http://cpat-api:8000
TRANSACCIONES_URL=http://cpat-api:8000
REPORTES_URL=http://cpat-api:8000
PERIODOS_SRV_URL=http://cpat-api:8000/estado-periodo
PERIODS_SRV_URL=http://cpat-api:8000/estado-periodo
CPAT_TRX_ELIMINAR_ARCHIVO=http://cpat-api:8000/transacciones/archivo
NOTIFICADOR_SRV_URL=http://cpat-api:8000
URL_CTD=http://localhost:8010

# --- gestor / email / RNT (vacío en local salvo que se pruebe el módulo) ---
URL_GESTOR_CODIGO=https://codificador.digital.gob.cl
JOB_GESTOR_CODIGO_TIMEOUT=30
JOB_TIME_OUT=30
KEY_GESTOR_CODIGO=
EMAIL_API_URL=
EMAIL_FROM_ADDRESS=
EMAIL_API_KEY=
DEFAULT_NOTIFICATION_EMAIL=
RNT_LOGIN_URL=https://test.digital.gob.cl
RNT_URL=https://test.digital.gob.cl
RNT_TIMEOUT=30
RNT_LOGIN=
RNT_PASSWORD=
RUT_CREADOR_RNT=
ORG_CERTIFICATES_INTEGRATION_ENDPOINT=

# --- perfiles (mismo catálogo que cert) ---
PERFIL_ADMIN_ID=1
PERFIL_CTD_ID=2
PERFIL_AI_ID=3
PERFIL_EDITOR_ID=4
INVITADO_GENERAL_ID=6
INVITADO_MINISTERIAL_ID=7
ID_NIVEL_0=83
ID_NIVEL_DIGITALIZACION=23
TTL_MLS_PERIOD_ID=86400000
PERIODOS_TIMEOUT=30

# --- contenidos / docs ---
CACHE_TTL=3600
CACHE_DOC_KEY_PREFIX=documents_
DOC_KEY_NAME=id
DOC_SEARCH_FIELDS=id,document_location,doc_title,doc_description,document_type,publication_date,document_size_mb,title,fecha_actualizacion,doc_type,url_resource
DOC_UPDATE_FIELDS=doc_title,document_location,doc_description,document_type,publication_date,document_size_mb,fecha_actualizacion,modificado_por,title,doc_type,url_resource
HELP_DOC_KEY_NAME=id
MANUAL_KEY_NAME=id
NOTIFICATION_UPDATE_FIELDS=subject,recipients,body,from_id,template_id,send_date,updated_by,updated_date
ELIMIMINAR_ARCHIVO_TRX=DROP_TRANSACCIONES

# --- workers (docker compose --profile workers) ---
# administracion -> WORKER_MODULE=administracion  QUEUE_NAME=administracion_process
# auditoria      -> WORKER_MODULE=auditoria       QUEUE_NAME=auditoria
# caracterizacion-> WORKER_MODULE=caracterizacion  QUEUE_NAME=rnt_integracion
# reporte        -> WORKER_MODULE=reporte         QUEUE_NAME=reportes
"""
    body = body.replace("__AWS_ACCESS_KEY_ID__", key_id).replace(
        "__AWS_SECRET_ACCESS_KEY__", key_secret
    )
    GH_LOCAL.parent.mkdir(parents=True, exist_ok=True)
    GH_LOCAL.write_text(body, encoding="utf-8")
    return bool(key_id and key_secret)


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
    s3 = sm_secret(SECRET_LOCAL_S3)
    if write_compose_local_env(s3):
        filled.append("S3_KEYS(SM)")
        print(f"  inventario local compose: {GH_LOCAL}")
    else:
        print(
            f"  inventario local compose: {GH_LOCAL} (S3 keys vacías; aplica 4_s3)",
            file=sys.stderr,
        )
    print("  rellenado: " + (", ".join(filled) if filled else "solo hosts/S3 (faltó SM o kubectl)"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
