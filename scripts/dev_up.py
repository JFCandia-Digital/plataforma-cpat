#!/usr/bin/env python3
"""Levanta CPAT API en el laptop (Windows / Linux / Mac Intel / Mac M).

Devel es la ley del código. Este script solo arma el entorno: Redis local,
RDS y S3 de cert, el .env que te pasaron.

  1. Pegá el .env (KEY=value) en scripts/env.local
  2. python3 scripts/dev_up.py
     Windows: py -3 scripts\\dev_up.py   o   scripts\\dev-up.cmd

No imprime secretos. No materializa nada desde AWS.
Guía: docs/local-env.md · docs/devel-es-la-ley.md
"""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
EXAMPLE = ROOT / ".env.example"
DEST_ENV = ROOT / ".env"
PASTE_CANDIDATES = (
    SCRIPTS / "env.local",
    SCRIPTS / ".env",
    ROOT / ".env",
)

REQUIRED = (
    "JWT_SECRET_KEY",
    "DB_HOST",
    "DB_USER",
    "DB_PASS",
    "DB_DATABASE",
    "REDIS_URL",
)

# Nombres que el módulo autenticacion de devel ya usa.
ALIASES = {
    "DB_PASSWORD": "DB_PASS",
    "CU_CLIENT_ID": "CLAVE_UNICA_CLIENT_ID",
    "CU_CLIENT_SECRET": "CLAVE_UNICA_CLIENT_SECRET",
    "REDIRECT": "CLAVE_UNICA_REDIRECT_URI",
    "REDIRECT_URL": "CLAVE_UNICA_REDIRECT_URI",
    "CLAVE_UNICA_TOKEN_URL": "CLAVE_UNICA_OPENID_TOKEN",
    "CLAVE_UNICA_USERINFO_URL": "CLAVE_UNICA_OPENID_USER_INFO",
    "CLAVEUNICA_AUTH_ENDPOINT": "CLAVE_UNICA_AUTH_ENDPOINT",
    "DB_TARGET_SESSION_ATTRS": "TARGET_SESSION_ATTRS",
}

SECRET_KEYS = {
    "DB_PASS",
    "DB_PASSWORD",
    "JWT_SECRET_KEY",
    "CLAVE_UNICA_CLIENT_SECRET",
    "CU_CLIENT_SECRET",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_ACCESS_KEY_ID",
    "RNT_PASSWORD",
    "EMAIL_API_KEY",
    "RNT_LOGIN",
}


def path_for_log(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def info(msg: str) -> None:
    print(f"→ {msg}")


def warn(msg: str) -> None:
    print(f"! {msg}")


def die(msg: str, code: int = 1) -> None:
    print(f"x {msg}", file=sys.stderr)
    raise SystemExit(code)


def looks_like_kubectl_describe(text: str) -> bool:
    return "Name:" in text and "Namespace:" in text and "----" in text and "Data" in text


def looks_like_devel_rds(host: str) -> bool:
    h = (host or "").lower()
    return any(tok in h for tok in ("aurora", ".devel.", "cpat-devel", "-devel-", "devel.cluster"))


def looks_like_non_cert_bucket(name: str) -> bool:
    n = (name or "").lower()
    if not n or n == "bucket-cpat-cert":
        return False
    return any(tok in n for tok in ("devel", "prod", "cpat.gob.cl", "contenidos.cpat"))


def read_text_smart(path: Path) -> str:
    raw = path.read_bytes()
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16")
    return raw.decode("utf-8-sig", errors="replace")


def remap_cluster_redis(out: dict[str, str]) -> bool:
    host = (out.get("REDIS_HOST") or "").strip()
    url = (out.get("REDIS_URL") or "").strip()
    clusterish = host in {"redis", "cpat-redis"} or any(
        tok in url
        for tok in (
            "://redis:",
            "://cpat-redis:",
            "://redis.cpat",
            "://cpat-redis.cpat",
        )
    )
    if not clusterish:
        return False
    out["REDIS_HOST"] = "127.0.0.1"
    out["REDIS_PORT"] = "6380"
    out["REDIS_URL"] = "redis://127.0.0.1:6380/0"
    return True


def parse_dotenv(text: str) -> dict[str, str]:
    data: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
            val = val[1:-1]
        if key:
            data[key] = val
    return data


def apply_aliases(data: dict[str, str]) -> tuple[dict[str, str], list[str]]:
    out = dict(data)
    notes: list[str] = []
    for old, new in ALIASES.items():
        if old in out and (new not in out or not str(out.get(new) or "").strip()):
            out[new] = out[old]
            notes.append(f"{old} → {new}")
    return out, notes


def load_example_defaults() -> dict[str, str]:
    if not EXAMPLE.is_file():
        return {}
    return parse_dotenv(EXAMPLE.read_text(encoding="utf-8"))


def write_env(values: dict[str, str]) -> None:
    lines = [
        "# Generado por scripts/dev_up.py. No commitear.",
        "# Código = devel. Datos = RDS/S3 cert. docs/devel-es-la-ley.md",
        "",
    ]
    example_text = EXAMPLE.read_text(encoding="utf-8") if EXAMPLE.is_file() else ""
    seen: set[str] = set()
    for raw in example_text.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            lines.append(raw)
            continue
        if "=" not in raw:
            lines.append(raw)
            continue
        key = raw.split("=", 1)[0].strip()
        if key in values:
            lines.append(f"{key}={values[key]}")
            seen.add(key)
        else:
            lines.append(raw)
    extra = [k for k in values if k not in seen and k not in ALIASES]
    if extra:
        lines.append("")
        lines.append("# Extraídas del archivo que pegaste (no estaban en .env.example)")
        for key in extra:
            lines.append(f"{key}={values[key]}")
    DEST_ENV.write_text("\n".join(lines) + "\n", encoding="utf-8")


def missing_required(values: dict[str, str]) -> list[str]:
    miss = []
    for key in REQUIRED:
        if not str(values.get(key) or "").strip():
            miss.append(key)
    return miss


def platform_label() -> str:
    system = platform.system()
    mach = platform.machine().lower()
    if system == "Darwin":
        chip = "Apple Silicon" if mach in {"arm64", "aarch64"} else "Intel"
        return f"macOS {chip} ({mach})"
    if system == "Windows":
        return f"Windows {mach}"
    return f"{system} {mach}"


def is_windows() -> bool:
    return os.name == "nt" or platform.system() == "Windows"


def which(cmd: str) -> str | None:
    return shutil.which(cmd)


def run(cmd: list[str], **kwargs) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(ROOT), **kwargs)


def docker_compose() -> list[str]:
    docker = which("docker")
    if docker:
        probe = subprocess.run(
            [docker, "compose", "version"],
            capture_output=True,
            text=True,
        )
        if probe.returncode == 0:
            return [docker, "compose"]
    old = which("docker-compose")
    if old:
        return [old]
    die(
        "No encuentro Docker Compose. Instalalo (Docker Desktop en Windows/Mac, "
        "o el plugin compose en Linux) y volvé a correr este script."
    )


def wait_port(host: str, port: int, seconds: float = 30.0) -> bool:
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            with socket.create_connection((host, port), timeout=1.5):
                return True
        except OSError:
            time.sleep(0.4)
    return False


def check_tcp(host: str, port: int, seconds: float = 5.0) -> bool:
    try:
        with socket.create_connection((host, int(port)), timeout=seconds):
            return True
    except OSError:
        return False


def resolve_python() -> list[str]:
    venv = venv_python()
    if venv is not None:
        return [str(venv)]
    poetry = which("poetry")
    if poetry:
        return [poetry, "run", "python"]
    return [sys.executable]


def venv_python() -> Path | None:
    unix = ROOT / ".venv" / "bin" / "python"
    win = ROOT / ".venv" / "Scripts" / "python.exe"
    if unix.is_file():
        return unix
    if win.is_file():
        return win
    return None


def ensure_poetry_install(*, skip: bool, force: bool) -> None:
    if skip and not force:
        return
    if venv_python() is not None and not force:
        info("venv ya existe (.venv). Salto poetry install. Usá --install para forzar.")
        return
    poetry = which("poetry")
    if not poetry:
        warn(
            "Poetry no está en el PATH. Instalá https://python-poetry.org/docs/#installation "
            "y corré: poetry install"
        )
        return
    info("poetry install (primera vez puede tardar; WeasyPrint pide pango/cairo del sistema)")
    proc = run([poetry, "install"], check=False)
    if proc.returncode != 0:
        die(
            "poetry install falló. Windows Intel usa psycopg2-binary (pyproject). "
            "WeasyPrint: Mac `brew install pango gdk-pixbuf libffi`; "
            "Ubuntu `sudo apt-get install -y libpango-1.0-0 libpangocairo-1.0-0 libgdk-pixbuf-2.0-0`; "
            "Windows: https://doc.courtbouillon.org/weasyprint/stable/first_steps.html"
        )


def pick_paste(explicit: str | None) -> Path | None:
    if explicit:
        path = Path(explicit).expanduser()
        if not path.is_file():
            die(f"No encuentro el archivo: {path}")
        return path
    for cand in PASTE_CANDIDATES:
        if cand.is_file() and cand.resolve() != EXAMPLE.resolve():
            return cand
    return None


def ingest_paste(path: Path) -> dict[str, str]:
    text = read_text_smart(path)
    if looks_like_kubectl_describe(text):
        die(
            f"{path_for_log(path)} parece un ConfigMap de kubectl describe (devel), no un .env.\n"
            "  El código es devel; los datos del laptop son RDS/S3 de cert.\n"
            "  Copiá scripts/env.local.example a scripts/env.local y pegá KEY=value "
            "(DB_PASS, JWT_SECRET_KEY, CLAVE_UNICA_* de cert)."
        )
    parsed = parse_dotenv(text)
    if not parsed:
        die(f"{path_for_log(path)} no tiene líneas KEY=value. Pegá el .env en formato dotenv.")
    merged, notes = apply_aliases(parsed)
    if notes:
        info("Nombres de devel autenticacion: " + ", ".join(notes))
    defaults = load_example_defaults()
    out = dict(defaults)
    out.update({k: v for k, v in merged.items() if str(v).strip() != ""})
    if looks_like_devel_rds(out.get("DB_HOST") or ""):
        die(
            "DB_HOST parece de devel (Aurora / cluster devel). "
            "En el laptop la base es RDS cert (rds-cpat-cert…). "
            "El código es devel; los datos no se mezclan. docs/devel-es-la-ley.md"
        )
    for key in ("S3_BUCKET_NAME", "S3_UPLOAD_BUCKET", "S3_REPORTS_BUCKET", "S3_UPLOAD_BUCKET_PA"):
        if looks_like_non_cert_bucket(out.get(key) or ""):
            warn(
                f"{key} no es bucket-cpat-cert. En cert hay un solo bucket. "
                "Revisá docs/devel-es-la-ley.md § Un bucket S3."
            )
    if remap_cluster_redis(out):
        info("REDIS_* apuntaban al cluster; las dejé en Redis local (127.0.0.1:6380).")
    if out.get("FORCE_HTTPS", "").lower() == "true":
        out["FORCE_HTTPS"] = "false"
        info("FORCE_HTTPS=false en el laptop (Talisman no debe redirigir /health).")
    env_name = (out.get("ENVIRONMENT") or "").lower()
    if env_name in {"cert", "prod", "production"}:
        out["ENVIRONMENT"] = "local"
        info("ENVIRONMENT=local en el laptop (así /auth/local existe; en el cluster cert sigue 404).")
    base = (out.get("BASE_URL") or "").strip()
    if base and not base.endswith("/"):
        out["BASE_URL"] = base + "/"
        info("BASE_URL ahora termina en / (el redirect de autenticacion concatena auth/callback).")
    return out


def start_redis() -> None:
    compose = docker_compose()
    info("docker compose up -d cpat-redis (puerto host 6380)")
    proc = run(compose + ["up", "-d", "cpat-redis"], check=False)
    if proc.returncode != 0:
        die("No pude levantar Redis. ¿Docker Desktop / el daemon está corriendo?")
    if not wait_port("127.0.0.1", 6380, 40):
        die("Redis no abrió 127.0.0.1:6380. docker compose logs cpat-redis")
    info("Redis listo en 127.0.0.1:6380")


def check_rds(values: dict[str, str]) -> None:
    host = values.get("DB_HOST") or ""
    port = int(values.get("DB_PORT") or "5432")
    if not host:
        return
    info(f"TCP a RDS {host}:{port} (sin imprimir password)")
    if check_tcp(host, port, 6):
        info("RDS alcanzable. VPN OK.")
        return
    warn(
        "No hay TCP al RDS. Conectá la VPN (10.77.40.0/24) y reintentá. "
        "El security group no se abre a internet."
    )


def start_api(values: dict[str, str]) -> None:
    py = resolve_python()
    port = str(values.get("PORT") or "8000")
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    for key, val in values.items():
        env[str(key)] = str(val)
    env["PORT"] = port
    if is_windows():
        info(f"Windows: waitress en 0.0.0.0:{port} (gunicorn no hace fork acá)")
        boot = (
            "from waitress import serve\n"
            "from backend.wsgi import application\n"
            f"serve(application, listen='0.0.0.0:{port}')\n"
        )
        cmd = py + ["-c", boot]
    else:
        info(f"{platform_label()}: gunicorn en 0.0.0.0:{port}")
        gconf = ROOT / "docker" / "gunicorn_conf.py"
        cmd = py + ["-m", "gunicorn", "--config", str(gconf), "backend.wsgi:application"]
    print()
    info(f"Swagger: http://127.0.0.1:{port}/docs")
    info("Login devel: GET /oauth  ·  atajo laptop: POST /auth/local")
    info("Ctrl+C para cortar.")
    print()
    raise SystemExit(subprocess.call(cmd, cwd=str(ROOT), env=env))


def cmd_help_paste() -> None:
    dest = SCRIPTS / "env.local"
    if dest.exists():
        info(f"Ya existe {dest}. Editá ese archivo y corré de nuevo.")
        return
    example = SCRIPTS / "env.local.example"
    if example.is_file():
        dest.write_text(example.read_text(encoding="utf-8"), encoding="utf-8")
    else:
        dest.write_text(
            "# Pegá acá KEY=value. No subas este archivo a git.\n",
            encoding="utf-8",
        )
    info(f"Creé {dest}. Pegá el .env y corré: python3 scripts/dev_up.py")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Levantar CPAT API local (Redis Docker + RDS/S3 cert). Devel es la ley del código.",
    )
    p.add_argument(
        "--from",
        dest="src",
        help="Archivo KEY=value (si omitís, usa scripts/env.local o .env)",
    )
    p.add_argument("--check", action="store_true", help="Valida .env, Redis y RDS. No arranca Gunicorn.")
    p.add_argument("--no-redis", action="store_true", help="No toca Docker.")
    p.add_argument("--no-start", action="store_true", help="Prepara .env y Redis; no arranca el API.")
    p.add_argument("--install", action="store_true", help="Fuerza poetry install.")
    p.add_argument("--skip-install", action="store_true", help="No corre poetry install.")
    p.add_argument(
        "--init",
        action="store_true",
        help="Crea scripts/env.local vacío para que pegues el .env.",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    info(f"Equipo: {platform_label()} · Python {platform.python_version()}")
    if sys.version_info[:2] != (3, 13):
        warn(
            f"Python {platform.python_version()} — pyproject pide 3.13. "
            "En 3.12- o 3.14 WeasyPrint/psycopg pueden no tener rueda. "
            "Mac: brew install python@3.13 · Windows: python.org 3.13 · Linux: pyenv o deadsnakes."
        )

    if args.init:
        cmd_help_paste()
        return 0

    src = pick_paste(args.src)
    if src is None:
        warn("No hay scripts/env.local ni .env.")
        print("  python3 scripts/dev_up.py --init")
        print("  Pegá el .env (KEY=value) en scripts/env.local")
        print("  python3 scripts/dev_up.py")
        return 2

    info(f"Leo {path_for_log(src)}")
    values = ingest_paste(src)
    write_env(values)
    info(f"Escribí {DEST_ENV.name} (gitignored).")

    miss = missing_required(values)
    if miss:
        die(
            "Faltan valores en el .env (no se muestran): "
            + ", ".join(miss)
            + ".\n  Completalos en scripts/env.local y reejecutá. "
            "DB_PASS / JWT_SECRET_KEY / CLAVE_UNICA_* salen del Environment cert o de SM."
        )

    present = [k for k in REQUIRED if str(values.get(k) or "").strip()]
    info("Claves listas: " + ", ".join(present) + " (valores ocultos).")

    if not args.no_redis:
        start_redis()
    check_rds(values)

    if args.check or args.no_start:
        info("Listo. Arranque: python3 scripts/dev_up.py")
        info("Front: en cpat-front, API_BASE=http://127.0.0.1:8000 y yarn dev")
        return 0

    ensure_poetry_install(skip=args.skip_install, force=args.install)
    start_api(values)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\ncorte.")
        raise SystemExit(130)
