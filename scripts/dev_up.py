#!/usr/bin/env python3
"""Levanta CPAT API en el notebook (Windows / Linux / Mac Intel / Mac M).

Sin flags, si hay terminal, ofrece un menú (Docker, host, tu Postgres, workers).

  macOS / Linux:  python3 scripts/dev_up.py --stack host-env-db
  macOS, si python3 es el del sistema:  python3.13 scripts/dev_up.py --stack host-env-db
  Windows:  py -3 scripts\\dev_up.py --stack host-env-db

  --stack host-env-db     API en tu máquina, Redis Docker, Postgres del .env
  --stack host-local-db   API en tu máquina, Redis y Postgres Docker (schema vacío)
  --stack docker          Redis + Postgres vacío + API en Docker
  --stack docker-env-db   API y Redis en Docker, Postgres del .env (sin VPN del host)
  --stack prepare         Solo arma el .env
  --workers               También los workers RQ
  --postgres local|env    Atajo (host-local-db / host-env-db). local = schema vacío

No imprime secretos. Guía: docs/guia-del-desarrollador.md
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

POSTGRES_MODES = ("local", "env")
STACKS = ("docker", "host-local-db", "host-env-db", "docker-env-db", "prepare")
STACK_POSTGRES = {
    "docker": "local",
    "host-local-db": "local",
    "host-env-db": "env",
    "docker-env-db": "env",
    "prepare": None,
}

# API en el host → este Postgres (puerto publicado 5433).
COMPOSE_POSTGRES = {
    "DB_HOST": "127.0.0.1",
    "DB_PORT": "5433",
    "DB_USER": "cpat",
    "DB_PASS": "cpat_local",
    "DB_DATABASE": "cpat",
}

LOCAL_JWT_PLACEHOLDER = "local-dev-not-for-cluster"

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


# El proceso las lee fuera del código Python (gunicorn, el SDK de trazas, el shell).
RUNTIME_ENV = {
    "PYTHONPATH",
    "WEB_CONCURRENCY",
    "GUNICORN_TIMEOUT",
    "PORT",
    "HOST",
    "PATH",
    # boto3 las lee del entorno; el código no llama os.getenv con estos nombres.
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_SESSION_TOKEN",
    "AWS_REGION",
    "AWS_DEFAULT_REGION",
    # El script de arranque las vuelve a leer.
    "CPAT_POSTGRES",
    "CPAT_STACK",
}


def used_env_names() -> set[str]:
    """Nombres que el backend realmente lee. No incluye valores."""
    import re

    pat = re.compile(
        r"""(?:os\.(?:environ(?:\.get)?|getenv)|environ(?:\.get)?|config|_env_int|_env)\(\s*['"]([A-Z][A-Z0-9_]+)['"]"""
        r"""|os\.environ\[\s*['"]([A-Z][A-Z0-9_]+)['"]"""
    )
    found: set[str] = set()
    roots = [ROOT / "backend", ROOT / "docker"]
    for base in roots:
        if not base.is_dir():
            continue
        for path in base.rglob("*"):
            if "__pycache__" in path.parts or path.suffix not in {".py"}:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for match in pat.finditer(text):
                found.add(match.group(1) or match.group(2))
    return found


def unused_env_keys(values: dict[str, str]) -> list[str]:
    used = used_env_names() | RUNTIME_ENV
    out = []
    for key in values:
        if key.startswith("OTEL_"):
            continue
        if key in ALIASES:
            out.append(key)
            continue
        if key in used:
            continue
        out.append(key)
    return out


def write_unused_note(values: dict[str, str]) -> None:
    """Lista nombres que están en el .env y el código no lee. No borra nada."""
    unused = unused_env_keys(values)
    dest = ROOT / ".not.env.for.delete"
    lines = [
        "# Nombres presentes en .env que backend/ no lee.",
        "# Bórralos a mano de .env y de scripts/env.local si confirmas que no los usa el proceso.",
        "# Este archivo no borra nada y no lleva valores.",
        "",
    ]
    lines.extend(unused)
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if unused:
        info(
            f"Hay {len(unused)} nombres en el .env que el backend no lee. "
            "La lista está en .not.env.for.delete (sin valores)."
        )


def _aws_export(profile: str) -> dict[str, str] | None:
    """Llaves temporales del perfil de esta máquina. None si no hay CLI o la sesión no sirve."""
    try:
        proc = subprocess.run(
            ["aws", "configure", "export-credentials", "--profile", profile, "--format", "env"],
            capture_output=True,
            text=True,
            timeout=25,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if proc.returncode != 0:
        return None
    data = parse_dotenv(proc.stdout)
    if not str(data.get("AWS_ACCESS_KEY_ID") or "").strip():
        return None
    return data


def fill_generated_s3(values: dict[str, str], exporter=None) -> str:
    """Completa S3 en el dict que va al .env.

    Si ya hay llaves, se respetan (quien no tiene consola las pega).
    Si están vacías, se piden al perfil de esta máquina. AWS_PROFILE no se escribe:
    el contenedor no tiene ese archivo.
    Devuelve 'pegadas', 'generadas' o 'vacias'.
    """
    values.pop("AWS_PROFILE", None)
    values.pop("AWS_SDK_LOAD_CONFIG", None)
    key_id = str(values.get("AWS_ACCESS_KEY_ID") or "").strip()
    secret = str(values.get("AWS_SECRET_ACCESS_KEY") or "").strip()
    if key_id and secret:
        return "pegadas"
    profile = (os.environ.get("AWS_PROFILE") or "").strip()
    if not profile:
        return "vacias"
    export = exporter if exporter is not None else _aws_export
    data = export(profile)
    if not data:
        return "vacias"
    for name in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
        got = str(data.get(name) or "").strip()
        if got:
            values[name] = got
    if not str(values.get("AWS_REGION") or "").strip():
        values["AWS_REGION"] = "us-west-2"
    return "generadas"


def write_env(values: dict[str, str], s3_origin: str = "vacias") -> None:
    if s3_origin == "generadas":
        s3_line = (
            "# S3: AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY y AWS_SESSION_TOKEN "
            "las completó este script desde el perfil de esta máquina. Vencen: vuelve a correr dev_up."
        )
    elif s3_origin == "pegadas":
        s3_line = (
            "# S3: AWS_ACCESS_KEY_ID y AWS_SECRET_ACCESS_KEY vienen del archivo que pegaste. "
            "No hace falta perfil ni consola."
        )
    else:
        s3_line = (
            "# S3: AWS_ACCESS_KEY_ID y AWS_SECRET_ACCESS_KEY están vacías. "
            "Pégalas (canal privado) o corre dev_up en una máquina que ya tenga perfil."
        )
    lines = [
        "# Generado por scripts/dev_up.py. No commitear.",
        "# Postgres: CPAT_POSTGRES y CPAT_STACK las escribe este script.",
        s3_line,
        "# No dejes AWS_PROFILE en este archivo: el contenedor no tiene ese perfil.",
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
    write_unused_note(values)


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


def python313_hint(system: str, machine: str) -> str:
    mach = (machine or "").lower()
    if system == "Darwin":
        if mach in {"arm64", "aarch64"}:
            return "/opt/homebrew/bin/python3.13"
        return "/usr/local/bin/python3.13"
    if system == "Windows":
        return "py -3.13 (instala 3.13 desde python.org y marca Add python.exe to PATH)"
    return "python3.13 (pyenv o deadsnakes)"


def interpreter_313_command(system: str, lookup) -> list[str] | None:
    """Comando para lanzar 3.13, sin comprobar que esa versión esté instalada."""
    if system == "Windows":
        py = lookup("py")
        if py:
            return [py, "-3.13"]
        return None
    found = lookup("python3.13")
    if found:
        return [found]
    return None


def python_313_runs(launch: list[str]) -> bool:
    proc = subprocess.run(
        launch + ["-c", "import sys; raise SystemExit(0 if sys.version_info[:2]==(3,13) else 1)"],
        capture_output=True,
        text=True,
    )
    return proc.returncode == 0


def maybe_reexec_python313() -> None:
    """Una vez: si este intérprete no es 3.13 y hay otro 3.13, sigue con ese."""
    if os.environ.get("CPAT_PY_REEXEC") == "1":
        return
    if sys.version_info[:2] == (3, 13):
        return
    launch = interpreter_313_command(platform.system(), which)
    if not launch or not python_313_runs(launch):
        return
    script = str(Path(__file__).resolve())
    argv = launch + [script, *sys.argv[1:]]
    env = os.environ.copy()
    env["CPAT_PY_REEXEC"] = "1"
    info(f"Este Python es {platform.python_version()}. Sigo con {' '.join(launch)}.")
    if is_windows():
        raise SystemExit(subprocess.call(argv, env=env))
    os.execvpe(argv[0], argv, env)


def brew_lib_dir(prefix: str | None) -> str | None:
    if not prefix or not str(prefix).strip():
        return None
    return str(Path(str(prefix).strip()) / "lib")


def brew_prefix() -> str | None:
    brew = which("brew")
    if not brew:
        return None
    proc = subprocess.run([brew, "--prefix"], capture_output=True, text=True)
    if proc.returncode != 0:
        return None
    text = (proc.stdout or "").strip()
    return text or None


def macos_pango_present(prefix: str | None) -> bool:
    lib = brew_lib_dir(prefix)
    if not lib:
        return False
    folder = Path(lib)
    if not folder.is_dir():
        return False
    return any(folder.glob("libpango-1.0*.dylib"))


def apply_macos_library_path(env: dict[str, str]) -> None:
    if platform.system() != "Darwin":
        return
    lib = brew_lib_dir(brew_prefix())
    if not lib or not Path(lib).is_dir():
        return
    key = "DYLD_FALLBACK_LIBRARY_PATH"
    parts = [p for p in env.get(key, "").split(":") if p]
    if lib not in parts:
        parts.insert(0, lib)
    env[key] = ":".join(parts)


def warn_native_deps() -> None:
    system = platform.system()
    if system == "Linux" and not which("pg_config"):
        warn(
            "Linux: psycopg2 se compila acá. Instala libpq-dev (Debian/Ubuntu) "
            "o libpq-devel (Fedora) y vuelve a correr el script."
        )
    if system == "Darwin" and not macos_pango_present(brew_prefix()):
        warn("macOS: brew install pango gdk-pixbuf libffi")


def native_dep_hint() -> str:
    system = platform.system()
    if system == "Windows":
        return (
            "WeasyPrint: https://doc.courtbouillon.org/weasyprint/stable/first_steps.html"
        )
    if system == "Darwin":
        return "WeasyPrint: brew install pango gdk-pixbuf libffi"
    return (
        "Linux: libpq-dev o libpq-devel, y "
        "libpango-1.0-0 libpangocairo-1.0-0 libgdk-pixbuf-2.0-0"
    )


def poetry_argv(
    poetry_path: str | None, extra: list[str], *, windows: bool
) -> list[str] | None:
    """En Windows un poetry.cmd no arranca con subprocess sin shell."""
    if not poetry_path:
        return None
    if windows and poetry_path.lower().endswith((".bat", ".cmd")):
        exe = Path(poetry_path).with_suffix(".exe")
        if exe.is_file():
            return [str(exe), *extra]
        comspec = os.environ.get("COMSPEC") or "cmd.exe"
        quoted = subprocess.list2cmdline([poetry_path, *extra])
        return [comspec, "/d", "/s", "/c", quoted]
    return [poetry_path, *extra]


def poetry_install_command(poetry_path: str | None, *, windows: bool) -> list[str] | None:
    return poetry_argv(poetry_path, ["install"], windows=windows)


def compose_failure_message(stderr: str, *, system: str | None = None) -> str:
    system = system if system is not None else platform.system()
    low = (stderr or "").lower()
    if system == "Linux" and "permission denied" in low and "docker" in low:
        return (
            "Docker rechazó el socket. En Linux tu usuario tiene que estar en el grupo docker "
            "(sudo usermod -aG docker $USER y vuelve a entrar a la sesión)."
        )
    return "Compose no pudo levantar el stack. ¿Docker está corriendo?"


def run_visible(cmd: list[str]) -> subprocess.CompletedProcess:
    proc = run(cmd, check=False, capture_output=True, text=True)
    if proc.stdout:
        sys.stdout.write(proc.stdout)
        if not proc.stdout.endswith("\n"):
            sys.stdout.write("\n")
    if proc.stderr:
        sys.stderr.write(proc.stderr)
        if not proc.stderr.endswith("\n"):
            sys.stderr.write("\n")
    return proc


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
        "o el plugin compose en Linux) y vuelve a correr este script."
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
        cmd = poetry_argv(poetry, ["run", "python"], windows=is_windows())
        if cmd:
            return cmd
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
        info("venv ya existe (.venv). Salto poetry install. Usa --install para forzar.")
        return
    warn_native_deps()
    cmd = poetry_install_command(which("poetry"), windows=is_windows())
    if not cmd:
        warn(
            "Poetry no está en el PATH. Instala https://python-poetry.org/docs/#installation "
            "y corre: poetry install"
        )
        return
    info("poetry install (primera vez puede tardar; WeasyPrint pide pango/cairo del sistema)")
    proc = run(cmd, check=False)
    if proc.returncode != 0:
        die("poetry install falló. " + native_dep_hint())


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
            f"{path_for_log(path)} parece un ConfigMap de kubectl describe, no un .env.\n"
            "  Copia scripts/env.local.example a scripts/env.local y pega KEY=value."
        )
    parsed = parse_dotenv(text)
    if not parsed:
        die(f"{path_for_log(path)} no tiene líneas KEY=value. Pega el .env en formato dotenv.")
    merged, notes = apply_aliases(parsed)
    if notes:
        info("Nombres canónicos: " + ", ".join(notes))
    defaults = load_example_defaults()
    out = dict(defaults)
    out.update({k: v for k, v in merged.items() if str(v).strip() != ""})
    if looks_like_devel_rds(out.get("DB_HOST") or ""):
        warn(
            "DB_HOST parece Aurora/devel. Si era a propósito, sigue. "
            "Si no, usa --postgres local o el host de tu propia base."
        )
    for key in ("S3_BUCKET_NAME", "S3_UPLOAD_BUCKET", "S3_REPORTS_BUCKET", "S3_UPLOAD_BUCKET_PA"):
        if looks_like_non_cert_bucket(out.get(key) or ""):
            warn(
                f"{key} no es bucket-cpat-cert. En este ambiente hay un solo bucket."
            )
    if remap_cluster_redis(out):
        info("REDIS_* apuntaban al cluster; las dejé en Redis local (127.0.0.1:6380).")
    if out.get("FORCE_HTTPS", "").lower() == "true":
        out["FORCE_HTTPS"] = "false"
        info("FORCE_HTTPS=false en el notebook (Talisman no debe redirigir /health).")
    env_name = (out.get("ENVIRONMENT") or "").lower()
    if env_name in {"cert", "prod", "production"}:
        out["ENVIRONMENT"] = "local"
        info("ENVIRONMENT=local en el notebook (así /auth/local existe; en el cluster cert sigue 404).")
    base = (out.get("BASE_URL") or "").strip()
    if base and not base.endswith("/"):
        out["BASE_URL"] = base + "/"
        info("BASE_URL ahora termina en / (el redirect de autenticacion concatena auth/callback).")
    return out


def apply_compose_postgres(values: dict[str, str]) -> dict[str, str]:
    """DB_* del Postgres de compose (API en el host → 127.0.0.1:5433)."""
    out = dict(values)
    out.update(COMPOSE_POSTGRES)
    out["CPAT_POSTGRES"] = "local"
    if not str(out.get("JWT_SECRET_KEY") or "").strip():
        out["JWT_SECRET_KEY"] = LOCAL_JWT_PLACEHOLDER
        warn("JWT_SECRET_KEY vacío: puse un valor solo para el notebook. Cámbialo si no es local.")
    return out


def prompt_yes_no(question: str, *, default: bool = False) -> bool:
    hint = "S/n" if default else "s/N"
    raw = input(f"{question} [{hint}]: ").strip().lower()
    if not raw:
        return default
    return raw in {"s", "si", "sí", "y", "yes"}


def prompt_stack(values: dict[str, str]) -> tuple[str, bool]:
    has_db = bool(str(values.get("DB_HOST") or "").strip())
    default = "3" if has_db else "1"
    print()
    print("Cómo quieres levantar el ambiente")
    print("(mismo CPAT de siempre: un proceso, las rutas no cambian)")
    print("  1) Todo en Docker          Redis + Postgres + API")
    print("  2) API en el host          Redis + Postgres de Docker")
    print("  3) API en el host          Redis Docker + tu Postgres (DB_* en el .env)")
    print("  4) API en Docker           Redis Docker + tu Postgres")
    print("  5) Solo armar el .env      no arranca servicios")
    print()
    raw = input(f"Elige 1-5 [{default}]: ").strip() or default
    mapping = {
        "1": "docker",
        "2": "host-local-db",
        "3": "host-env-db",
        "4": "docker-env-db",
        "5": "prepare",
        "docker": "docker",
        "local": "host-local-db",
        "env": "host-env-db",
    }
    stack = mapping.get(raw)
    if stack is None:
        die("Opción no válida. Usa 1 a 5.")
    workers = False
    if stack in {"docker", "docker-env-db", "host-local-db", "host-env-db"}:
        workers = prompt_yes_no("¿También workers RQ (reportes, RNT, tareas)?", default=False)
    return stack, workers


def resolve_stack(
    explicit_stack: str | None,
    explicit_postgres: str | None,
    values: dict[str, str],
    *,
    interactive: bool,
) -> tuple[str, str | None]:
    """Devuelve (stack, postgres_mode)."""
    if explicit_stack in STACKS:
        return explicit_stack, STACK_POSTGRES[explicit_stack]
    # El shell manda. CPAT_* guardado en el .env es la corrida anterior:
    # no puede pisar un DB_PORT que la persona acaba de escribir (5432, un RDS, etc.).
    shell_stack = (os.environ.get("CPAT_STACK") or "").strip()
    if shell_stack in STACKS:
        return shell_stack, STACK_POSTGRES[shell_stack]
    if explicit_postgres in POSTGRES_MODES:
        stack = "host-local-db" if explicit_postgres == "local" else "host-env-db"
        return stack, explicit_postgres
    shell_pg = (os.environ.get("CPAT_POSTGRES") or "").strip().lower()
    if shell_pg in POSTGRES_MODES:
        stack = "host-local-db" if shell_pg == "local" else "host-env-db"
        return stack, shell_pg
    own_port = (values.get("DB_PORT") or "").strip()
    own_db = bool((values.get("DB_HOST") or "").strip()) and own_port not in {"", "5433"}
    if not own_db:
        file_stack = (values.get("CPAT_STACK") or "").strip()
        if file_stack in STACKS:
            return file_stack, STACK_POSTGRES[file_stack]
        file_pg = (values.get("CPAT_POSTGRES") or "").strip().lower()
        if file_pg in POSTGRES_MODES:
            stack = "host-local-db" if file_pg == "local" else "host-env-db"
            return stack, file_pg
    if str(values.get("DB_HOST") or "").strip() and not interactive:
        return "host-env-db", "env"
    if not interactive:
        die(
            "Elige un stack: --stack docker|host-local-db|host-env-db|docker-env-db|prepare "
            "(o corre el script en una terminal y te pregunta)."
        )
    return "", None


def resolve_postgres_mode(
    explicit: str | None,
    values: dict[str, str],
    *,
    interactive: bool,
) -> str:
    _stack, mode = resolve_stack(None, explicit, values, interactive=interactive)
    if mode is None:
        if str(values.get("DB_HOST") or "").strip():
            return "env"
        die("Indicá --postgres local|env o --stack …")
    return mode


def compose_up_file_args(root: Path | None = None) -> list[str]:
    base = root or ROOT
    return ["-f", (base / "docker-compose.yml").as_posix()]


def compose_up_args(stack: str, *, workers: bool, root: Path | None = None) -> list[str]:
    base = root or ROOT
    args = compose_up_file_args(base)
    if stack == "docker":
        args += [
            "-f",
            (base / "docker-compose.postgres.yml").as_posix(),
            "--profile",
            "local-postgres",
        ]
    if workers and stack in {"docker", "docker-env-db"}:
        args += ["--profile", "workers"]
    args += ["up", "--build", "-d"]
    return args


def start_compose_stack(stack: str, *, workers: bool) -> None:
    compose = docker_compose()
    extra = compose_up_args(stack, workers=workers)
    info("docker compose " + " ".join(extra))
    proc = run_visible(compose + extra)
    if proc.returncode != 0:
        err = (proc.stderr or "") + "\n" + (proc.stdout or "")
        die(compose_failure_message(err))
    if not wait_port("127.0.0.1", 8000, 90):
        warn("El API aún no abre :8000. docker compose logs cpat-api")
        return
    info("API en http://127.0.0.1:8000  ·  Swagger /docs")


def minimal_env() -> dict[str, str]:
    values = load_example_defaults()
    values["ENVIRONMENT"] = "local"
    values["FORCE_HTTPS"] = "false"
    remap_cluster_redis(values)
    if not str(values.get("JWT_SECRET_KEY") or "").strip():
        values["JWT_SECRET_KEY"] = LOCAL_JWT_PLACEHOLDER
    return values


def print_ready(values: dict[str, str], stack: str) -> None:
    print()
    info("Listo para trabajar")
    info("  Swagger   http://127.0.0.1:8000/docs")
    info("  Login     GET /oauth  ·  atajo POST /auth/local")
    info(f"  Redis     {values.get('REDIS_HOST', '127.0.0.1')}:{values.get('REDIS_PORT', '6380')}")
    info(f"  Postgres  {values.get('DB_HOST', '?')}:{values.get('DB_PORT', '?')}")
    if stack == "docker":
        info("  API en Docker. Cortar: docker compose down")
    elif stack.startswith("host"):
        info("  API en este proceso. Ctrl+C corta el API (Redis/Postgres siguen).")
    info("  Front: API_* → http://127.0.0.1:8000")
    info("  Guía: docs/guia-del-desarrollador.md")


def start_postgres() -> None:
    compose = docker_compose()
    info("docker compose --profile local-postgres up -d cpat-postgres (host 5433)")
    proc = run_visible(
        compose
        + compose_up_file_args()
        + ["--profile", "local-postgres", "up", "-d", "cpat-postgres"]
    )
    if proc.returncode != 0:
        err = (proc.stderr or "") + "\n" + (proc.stdout or "")
        die(compose_failure_message(err) + " ¿El puerto 5433 está libre?")
    if not wait_port("127.0.0.1", 5433, 50):
        die("Postgres no abrió 127.0.0.1:5433. docker compose logs cpat-postgres")
    info("Postgres listo en 127.0.0.1:5433 (usuario cpat, base cpat, schema cpat).")


def start_redis() -> None:
    compose = docker_compose()
    info("docker compose up -d cpat-redis (puerto host 6380)")
    proc = run_visible(compose + compose_up_file_args() + ["up", "-d", "cpat-redis"])
    if proc.returncode != 0:
        err = (proc.stderr or "") + "\n" + (proc.stdout or "")
        die("No pude levantar Redis. " + compose_failure_message(err))
    if not wait_port("127.0.0.1", 6380, 40):
        die("Redis no abrió 127.0.0.1:6380. docker compose logs cpat-redis")
    info("Redis listo en 127.0.0.1:6380")


def check_postgres(values: dict[str, str], *, mode: str) -> None:
    host = values.get("DB_HOST") or ""
    port = int(values.get("DB_PORT") or "5432")
    if not host:
        return
    info(f"TCP a Postgres {host}:{port} (sin imprimir password)")
    if check_tcp(host, port, 6):
        info("Postgres alcanzable.")
        return
    if mode == "local":
        warn("No hay TCP a 127.0.0.1:5433. docker compose logs cpat-postgres")
        return
    extra = ""
    if port == 5433:
        extra = (
            " El 5433 es la Postgres vacía de Docker. "
            "Si la tuya escucha en 5432, deja DB_PORT=5432 en scripts/env.local "
            "y corre --stack host-env-db."
        )
    warn(
        f"No hay TCP a {host}:{port}. Si es un RDS, conecta la VPN. "
        f"Si es Postgres en esta máquina, confirma que ese puerto está abierto.{extra}"
    )


def upgrade_database(values: dict[str, str]) -> None:
    """Migraciones de backend/modules/migracion, en este proceso, antes de servir el API."""
    script = SCRIPTS / "db_upgrade.py"
    env = os.environ.copy()
    for key in ("DB_HOST", "DB_PORT", "DB_USER", "DB_PASS", "DB_DATABASE", "TARGET_SCHEMA"):
        val = values.get(key)
        if val:
            env[key] = str(val)
    py = resolve_python()
    info(f"Migraciones · host {values.get('DB_HOST') or '?'} (módulo migracion, sin imprimir la clave)")
    proc = subprocess.run([*py, str(script)], cwd=str(ROOT), env=env)
    if proc.returncode != 0:
        host = values.get("DB_HOST") or "?"
        port = values.get("DB_PORT") or "?"
        die(
            "Las migraciones no terminaron. El API no arrancó. "
            f"Postgres usado: {host}:{port}. "
            "Ese puerto sale de scripts/env.local si ese archivo existe; si no, del .env."
        )


def start_api(values: dict[str, str]) -> None:
    py = resolve_python()
    port = str(values.get("PORT") or "8000")
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    for key, val in values.items():
        env[str(key)] = str(val)
    env["PORT"] = port
    apply_macos_library_path(env)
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
        gconf = ROOT / "docker" / "backend" / "gunicorn_conf.py"
        if not gconf.is_file():
            die(f"No está el config de gunicorn: {gconf}")
        cmd = py + ["-m", "gunicorn", "--config", str(gconf), "backend.wsgi:application"]
    print()
    info(f"Swagger: http://127.0.0.1:{port}/docs")
    info("Login: GET /oauth  ·  atajo del notebook: POST /auth/local")
    info("Un API en este puerto. Módulos: backend/modules/")
    info("Ctrl+C para cortar.")
    print()
    raise SystemExit(subprocess.call(cmd, cwd=str(ROOT), env=env))


def cmd_help_paste() -> None:
    dest = SCRIPTS / "env.local"
    if dest.exists():
        info(f"Ya existe {dest}. Edita ese archivo y corre de nuevo.")
        return
    example = SCRIPTS / "env.local.example"
    if example.is_file():
        dest.write_text(example.read_text(encoding="utf-8"), encoding="utf-8")
    else:
        dest.write_text(
            "# Pega acá KEY=value. No subas este archivo a git.\n",
            encoding="utf-8",
        )
    info(f"Creé {dest}. Pega el .env y corre: python3 scripts/dev_up.py")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Levantar CPAT en el notebook. Sin flags, un menú de opciones.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Ejemplos:\n"
            "  macOS / Linux:  python3 scripts/dev_up.py --stack host-env-db\n"
            "  macOS, si python3 es el del sistema:  python3.13 scripts/dev_up.py --stack host-env-db\n"
            "  Windows:  py -3 scripts\\dev_up.py --stack host-env-db\n"
            "  python3 scripts/dev_up.py --stack host-env-db --from scripts/env.local\n"
            "  python3 scripts/dev_up.py --stack host-local-db\n"
            "La base Docker (--stack host-local-db o docker) solo crea el schema cpat, vacío.\n"
        ),
    )
    p.add_argument(
        "--from",
        dest="src",
        help="Archivo KEY=value (si lo omites, usa scripts/env.local o .env)",
    )
    p.add_argument(
        "--stack",
        choices=STACKS,
        help="Cómo armar el ambiente. Sin esto (y sin --postgres), pregunta.",
    )
    p.add_argument(
        "--workers",
        action="store_true",
        help="También levanta workers RQ (en Docker, o te avisa si el API va en el host).",
    )
    p.add_argument(
        "--postgres",
        choices=POSTGRES_MODES,
        help="Atajo: local → host-local-db (schema vacío). env → host-env-db.",
    )
    p.add_argument("--check", action="store_true", help="Valida .env y puertos. No arranca el API.")
    p.add_argument("--no-redis", action="store_true", help="No toca Docker Redis.")
    p.add_argument(
        "--no-postgres",
        action="store_true",
        help="No levanta el Postgres de Docker (si ya está en 5433).",
    )
    p.add_argument("--no-start", action="store_true", help="Prepara .env; no arranca el API.")
    p.add_argument("--install", action="store_true", help="Fuerza poetry install.")
    p.add_argument("--skip-install", action="store_true", help="No corre poetry install.")
    p.add_argument(
        "--no-migrate",
        action="store_true",
        help="No corre alembic upgrade head (módulo migracion) contra el Postgres del .env.",
    )
    p.add_argument(
        "--init",
        action="store_true",
        help="Crea scripts/env.local vacío para que pegues el .env.",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        maybe_reexec_python313()
    args = build_parser().parse_args(argv)
    info(f"Equipo: {platform_label()} · Python {platform.python_version()}")
    if sys.version_info[:2] != (3, 13):
        hint = python313_hint(platform.system(), platform.machine())
        warn(
            f"Python {platform.python_version()} — pyproject pide 3.13. "
            "En 3.12- o 3.14 WeasyPrint/psycopg pueden no tener rueda. "
            f"Usa {hint}."
        )

    if args.init:
        cmd_help_paste()
        return 0

    src = pick_paste(args.src)
    if src is None:
        info("No hay .env todavía: armo uno mínimo (gitignored). Completá lo que quieras después.")
        values = minimal_env()
    else:
        info(f"Leo {path_for_log(src)}")
        values = ingest_paste(src)

    interactive = sys.stdin.isatty() and not args.check
    stack, mode = resolve_stack(args.stack, args.postgres, values, interactive=interactive)
    workers = bool(args.workers)
    if not stack and interactive:
        stack, workers = prompt_stack(values)
        mode = STACK_POSTGRES[stack]
        workers = workers or bool(args.workers)
    if not stack:
        die("No hay stack elegido.")
    if mode is None and stack != "prepare":
        mode = "env" if str(values.get("DB_HOST") or "").strip() else "local"

    info(
        f"Stack {stack}"
        + (f" · Postgres {'Docker :5433' if mode == 'local' else 'el de tu .env'}" if mode else "")
        + (" · workers" if workers else "")
    )
    if mode == "local":
        values = apply_compose_postgres(values)
    values["CPAT_POSTGRES"] = mode or ""
    values["CPAT_STACK"] = stack

    s3_origin = fill_generated_s3(values)
    write_env(values, s3_origin=s3_origin)
    info(f"Escribí {DEST_ENV.name} (gitignored). S3: {s3_origin}.")
    if s3_origin == "vacias":
        warn(
            "S3 quedó sin llaves. Pega AWS_ACCESS_KEY_ID y AWS_SECRET_ACCESS_KEY "
            "en scripts/env.local, o corre de nuevo con AWS_PROFILE en el entorno "
            "si esta máquina tiene perfil."
        )

    if stack == "prepare" or args.no_start:
        print_ready(values, stack)
        return 0

    if mode == "env":
        miss = missing_required(values)
        if miss:
            die(
                "Para usar tu Postgres hacen falta (valores ocultos): "
                + ", ".join(miss)
                + ".\n  Completa el .env o usa --stack docker / host-local-db "
                "(esa base Docker queda vacía)."
            )

    if stack in {"docker", "docker-env-db"}:
        if mode == "env" and not args.no_migrate and not args.check:
            ensure_poetry_install(skip=args.skip_install, force=args.install)
            upgrade_database(values)
        if stack == "docker" and not args.no_postgres:
            pass  # compose_up trae postgres
        start_compose_stack(stack, workers=workers)
        check_postgres(values, mode=mode or "local")
        print_ready(values, stack)
        if workers and stack == "docker-env-db":
            info("Workers en el mismo compose.")
        return 0

    if mode == "local" and not args.no_postgres:
        start_postgres()
    if not args.no_redis:
        start_redis()
    check_postgres(values, mode=mode or "env")

    if args.check:
        print_ready(values, stack)
        return 0

    if workers:
        info("API en el host: los workers se levantan aparte.")
        info("  docker compose --profile workers up -d")
        if mode == "local":
            info("  (con Postgres Docker: agregá -f docker-compose.postgres.yml --profile local-postgres)")

    ensure_poetry_install(skip=args.skip_install, force=args.install)
    if mode == "env" and not args.no_migrate:
        upgrade_database(values)
    print_ready(values, stack)
    start_api(values)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\ncorte.")
        raise SystemExit(130)
