#!/usr/bin/env python3
"""Crea, aplica y deshace una revisión de prueba en una Postgres desechable.

No lee el .env ni scripts/env.local. No se conecta a cert.
Necesita Docker. Al terminar borra el contenedor y el archivo de prueba.
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT / "backend" / "modules" / "migracion" / "migrations"
CONTAINER = "cpat-mig-check"
SLUG = "cpat_check_borrar"
TABLE = "cpat.migracion_check_borrar"

INNER = r"""
import subprocess
import sys
from pathlib import Path

def run(args):
    print("+", " ".join(args), flush=True)
    subprocess.run(args, check=True)

def out(args):
    return subprocess.check_output(args, text=True)

run(["pip", "install", "-q", "-r", "requirements.txt"])
heads = [line.split()[0] for line in out(["alembic", "heads"]).splitlines() if line.strip()]
if len(heads) != 1:
    print("Hace falta un solo head de Alembic. Hay:", heads, file=sys.stderr)
    raise SystemExit(1)
head = heads[0]
print("head", head, flush=True)
run(["alembic", "stamp", head])
run(["alembic", "revision", "-m", "SLUG"])
files = list(Path("data_migration/versions").glob("*SLUG.py"))
if len(files) != 1:
    print("No quedó un solo archivo de prueba:", files, file=sys.stderr)
    raise SystemExit(1)
path = files[0]
text = path.read_text()
old = "def upgrade() -> None:\n    pass\n\n\ndef downgrade() -> None:\n    pass\n"
new = (
    "def upgrade() -> None:\n"
    "    op.execute(\"CREATE TABLE TABLE_NAME (id integer primary key)\")\n\n\n"
    "def downgrade() -> None:\n"
    "    op.execute(\"DROP TABLE TABLE_NAME\")\n"
)
if old not in text:
    print("La plantilla de Alembic cambió.", file=sys.stderr)
    raise SystemExit(1)
path.write_text(text.replace(old, new))
print("creada", path.name, flush=True)
run(["alembic", "upgrade", "head"])
import os
import psycopg2
conn = psycopg2.connect(
    host=os.environ["DB_HOST"],
    port=os.environ["DB_PORT"],
    user=os.environ["DB_USER"],
    password=os.environ["DB_PASS"],
    dbname=os.environ["DB_DATABASE"],
)
conn.autocommit = True
cur = conn.cursor()
cur.execute("select to_regclass(%s)", ("TABLE_NAME",))
created = cur.fetchone()[0]
print("tabla_tras_upgrade", created, flush=True)
if created is None:
    raise SystemExit(1)
run(["alembic", "downgrade", "-1"])
cur.execute("select to_regclass(%s)", ("TABLE_NAME",))
dropped = cur.fetchone()[0]
print("tabla_tras_downgrade", dropped, flush=True)
if dropped is not None:
    raise SystemExit(1)
print("ok", flush=True)
""".replace("SLUG", SLUG).replace("TABLE_NAME", TABLE)


def docker(*args: str, input_text: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["docker", *args],
        input=input_text,
        text=True,
        capture_output=True,
        check=False,
    )


def wait_ready() -> bool:
    for _ in range(30):
        probe = docker("exec", CONTAINER, "pg_isready", "-U", "cpat")
        if probe.returncode == 0:
            return True
        time.sleep(1)
    return False


def remove_check_files() -> None:
    versions = DATABASE / "data_migration" / "versions"
    if not versions.is_dir():
        return
    for path in versions.glob(f"*{SLUG}.py"):
        path.unlink()
        print(f"borrado {path.relative_to(ROOT)}")


def main() -> int:
    if not (DATABASE / "alembic.ini").is_file():
        print("No encuentro backend/modules/migracion/migrations/alembic.ini.", file=sys.stderr)
        return 1
    info = docker("info")
    if info.returncode != 0:
        print("Docker no responde. Ábrelo y vuelve a correr este script.", file=sys.stderr)
        if info.stderr:
            print(info.stderr.strip(), file=sys.stderr)
        return 1
    remove_check_files()
    docker("rm", "-f", CONTAINER)
    started = docker(
        "run",
        "-d",
        "--name",
        CONTAINER,
        "-e",
        "POSTGRES_PASSWORD=cpat_check",
        "-e",
        "POSTGRES_USER=cpat",
        "-e",
        "POSTGRES_DB=cpat",
        "postgres:15",
    )
    if started.returncode != 0:
        print("No pude levantar la Postgres de prueba.", file=sys.stderr)
        if started.stderr:
            print(started.stderr.strip(), file=sys.stderr)
        return started.returncode or 1
    code = 1
    try:
        if not wait_ready():
            print("La Postgres de prueba no quedó lista.", file=sys.stderr)
            return 1
        print("Postgres de prueba lista. No usa el .env ni cert.")
        run = docker(
            "run",
            "--rm",
            "-i",
            "--network",
            f"container:{CONTAINER}",
            "-e",
            "DB_HOST=127.0.0.1",
            "-e",
            "DB_PORT=5432",
            "-e",
            "DB_USER=cpat",
            "-e",
            "DB_PASS=cpat_check",
            "-e",
            "DB_DATABASE=cpat",
            "-e",
            "TARGET_SCHEMA=cpat",
            "-v",
            f"{DATABASE}:/work",
            "-w",
            "/work",
            "python:3.13",
            "python",
            "-",
            input_text=INNER,
        )
        if run.stdout:
            print(run.stdout, end="" if run.stdout.endswith("\n") else "\n")
        if run.stderr:
            print(run.stderr, end="" if run.stderr.endswith("\n") else "\n", file=sys.stderr)
        code = run.returncode
        saw_cycle = "tabla_tras_upgrade" in run.stdout and "tabla_tras_downgrade None" in run.stdout
        if code == 0 and saw_cycle:
            print("El ciclo crear → aplicar → deshacer terminó bien.")
        else:
            print("El ciclo de migraciones no terminó bien.", file=sys.stderr)
            code = code or 1
        return code
    finally:
        remove_check_files()
        docker("rm", "-f", CONTAINER)
        print("Contenedor de prueba eliminado.")


if __name__ == "__main__":
    raise SystemExit(main())
