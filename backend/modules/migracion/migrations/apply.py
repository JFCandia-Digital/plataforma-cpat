#!/usr/bin/env python3
"""Aplica la cadena Alembic con `upgrade head`.

Lo llama el entrypoint solo si RUN_MIGRATIONS=true (el values del API).
Firma migra al arrancar, sin Job: el chart 0.4.0 no tiene plantilla de Job.
El advisory lock evita que las dos réplicas del API migren a la vez.
No hay stamp ni DELETE de alembic_version: una base vacía sube desde cero
y una base que ya tiene versión sigue desde ahí.
"""

from __future__ import annotations

import os
import sys

import psycopg2
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

# Constante fija. No es un secreto: solo identifica el lock de esta app.
LOCK_KEY = 748294211


def main() -> int:
    missing = [
        name for name in ("DB_HOST", "DB_USER", "DB_PASS", "DB_DATABASE") if not (os.environ.get(name) or "").strip()
    ]
    if missing:
        print("Faltan variables para migrar: " + ", ".join(missing), file=sys.stderr)
        return 1
    os.environ.setdefault("DB_PORT", "5432")
    os.environ.setdefault("TARGET_SCHEMA", "cpat")
    cfg = Config("alembic.ini")
    heads = ScriptDirectory.from_config(cfg).get_heads()
    if len(heads) != 1:
        print(f"La cadena debe tener un solo head. Hay: {heads}", file=sys.stderr)
        return 1
    conn = _connect()
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_lock(%s)", (LOCK_KEY,))
    try:
        command.upgrade(cfg, "head")
    finally:
        with conn.cursor() as cur:
            cur.execute("SELECT pg_advisory_unlock(%s)", (LOCK_KEY,))
        conn.close()
    print("alembic upgrade head terminó.")
    return 0


def _connect():
    return psycopg2.connect(
        host=os.environ["DB_HOST"],
        port=os.environ.get("DB_PORT") or "5432",
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASS"],
        dbname=os.environ["DB_DATABASE"],
    )


if __name__ == "__main__":
    raise SystemExit(main())
