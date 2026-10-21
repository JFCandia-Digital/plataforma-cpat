#!/usr/bin/env python3
"""Aplica la única cadena Alembic de este módulo.

La cadena debe tener un solo head. f8fcdc9d6523 es la revisión que
continúa 2316865e1329 con los cambios de url_path que ya corrieron en
cert. Si la base está en 2316865e1329 y la columna ya existe, se marca
f8fcdc9d6523 sin volver a ejecutarlas y se sigue hasta el head.
"""

from __future__ import annotations

import os
import sys

import psycopg2
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

URL_PATH_REVISION = "f8fcdc9d6523"
BEFORE_URL_PATH = "2316865e1329"


def main() -> int:
    missing = [name for name in ("DB_HOST", "DB_USER", "DB_PASS", "DB_DATABASE") if not (os.environ.get(name) or "").strip()]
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
    current = _current_versions()
    if current == [BEFORE_URL_PATH] and _url_path_exists():
        print(
            "url_path ya está en cpat.modulos. "
            f"Se marca {URL_PATH_REVISION} sin repetir esas revisiones.",
            flush=True,
        )
        command.stamp(cfg, URL_PATH_REVISION)
    elif (not current or any(version not in _known(cfg) for version in current)) and _product_tables_exist():
        print(
            "La versión guardada no está en esta cadena. "
            f"Se marca {BEFORE_URL_PATH} y se sigue.",
            flush=True,
        )
        if current:
            _clear_version_rows()
        command.stamp(cfg, BEFORE_URL_PATH)
        if _url_path_exists():
            command.stamp(cfg, URL_PATH_REVISION)
    command.upgrade(cfg, "head")
    print("alembic upgrade head terminó.")
    return 0


def _known(cfg: Config) -> set[str]:
    return {rev.revision for rev in ScriptDirectory.from_config(cfg).walk_revisions()}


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


def _url_path_exists() -> bool:
    with _connect() as conn:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = 'cpat'
                  AND table_name = 'modulos'
                  AND column_name = 'url_path'
                """
            )
            return cur.fetchone() is not None


if __name__ == "__main__":
    raise SystemExit(main())
