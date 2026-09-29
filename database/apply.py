#!/usr/bin/env python3
"""Aplica database/ sobre la base de las variables DB_*.

Si cpat.alembic_version apunta a una revisión de otro árbol
(el módulo backend/modules/migracion usa la misma tabla) y el
esquema ya tiene tablas, marca el head de producto ya aplicado
y solo corre lo que sea más nuevo. No rehace el historial.
"""

from __future__ import annotations

import os
import sys

import psycopg2
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

# Head de cpat-database que el esquema de cert ya tiene aplicado.
# La fila de versión fue pisada por el otro Alembic; no se vuelve a correr.
PRODUCT_BASELINE = "2316865e1329"


def main() -> int:
    missing = [name for name in ("DB_HOST", "DB_USER", "DB_PASS", "DB_DATABASE") if not (os.environ.get(name) or "").strip()]
    if missing:
        print("Faltan variables para migrar: " + ", ".join(missing), file=sys.stderr)
        return 1
    os.environ.setdefault("DB_PORT", "5432")
    os.environ.setdefault("TARGET_SCHEMA", "cpat")
    cfg = Config("alembic.ini")
    known = {rev.revision for rev in ScriptDirectory.from_config(cfg).walk_revisions()}
    if PRODUCT_BASELINE not in known:
        print(f"No está la revisión {PRODUCT_BASELINE} en database/.", file=sys.stderr)
        return 1
    current = _current_versions()
    has_tables = _product_tables_exist()
    foreign = (not current) or any(version not in known for version in current)
    if foreign and (has_tables or current):
        print(
            "La versión guardada no pertenece a database/. "
            f"Se marca {PRODUCT_BASELINE}, el head de producto ya aplicado, y se sigue.",
            flush=True,
        )
        if current:
            _clear_version_rows()
        command.stamp(cfg, PRODUCT_BASELINE)
    command.upgrade(cfg, "head")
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


def _clear_version_rows() -> None:
    with _connect() as conn:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("DELETE FROM cpat.alembic_version")


def _current_versions() -> list[str]:
    with _connect() as conn:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("SELECT to_regclass('cpat.alembic_version')")
            if cur.fetchone()[0] is None:
                return []
            cur.execute("SELECT version_num FROM cpat.alembic_version")
            return [row[0] for row in cur.fetchall()]


def _product_tables_exist() -> bool:
    with _connect() as conn:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("SELECT to_regclass('cpat.usuarios')")
            return cur.fetchone()[0] is not None


if __name__ == "__main__":
    raise SystemExit(main())
