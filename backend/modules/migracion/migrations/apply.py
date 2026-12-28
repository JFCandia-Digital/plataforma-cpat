#!/usr/bin/env python3
"""Aplica la cadena Alembic con `upgrade head`.

Lo llama el entrypoint solo si RUN_MIGRATIONS=true (el values del API).
Firma migra al arrancar, sin Job: el chart 0.4.0 no tiene plantilla de Job.
El advisory lock evita que las dos réplicas del API migren a la vez.
No hay stamp ni DELETE de alembic_version: una base vacía sube desde cero
y una base que ya tiene versión sigue desde ahí.

Excepción: un dump de la production antigua trae la marca 9611c2f091be y el
esquema de la revisión 166. Esa marca es el head, así que upgrade no haría
nada. Si falta modulos.url_path, se vuelve la marca a 30d97ecce7f6 y las
migraciones 167-190 corren. No se hace si el host es rds-cpat-prod.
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
# Marca del dump de la production antigua, y la revisión real de ese esquema.
MARCA_DUMP_PRODUCCION = "9611c2f091be"
REVISION_ESQUEMA_DEL_DUMP = "30d97ecce7f6"
HOST_BASE_ANTIGUA = "rds-cpat-prod"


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
        _rebobinar_dump_si_falta_el_esquema(conn)
        command.upgrade(cfg, "head")
    finally:
        with conn.cursor() as cur:
            cur.execute("SELECT pg_advisory_unlock(%s)", (LOCK_KEY,))
        conn.close()
    print("alembic upgrade head terminó.")
    return 0


def _rebobinar_dump_si_falta_el_esquema(conn) -> None:
    """Un dump limpio trae la marca del head y el esquema de la revisión 166.

    upgrade head no recorrería las migraciones 167-190. Se devuelve la marca
    a 30d97ecce7f6 solo cuando falta modulos.url_path, que es lo primero que
    agrega esa serie. Si la columna ya está, la base nueva o staging siguen
    en el head y no se repite nada. El host de la base antigua no se toca.
    """
    host = os.environ.get("DB_HOST") or ""
    if HOST_BASE_ANTIGUA in host:
        print("No se rebobina la marca: el host es la base antigua.", file=sys.stderr)
        return
    with conn.cursor() as cur:
        # Una base vacía todavía no tiene la tabla: upgrade head parte de cero.
        cur.execute(
            """
            SELECT 1
            FROM information_schema.tables
            WHERE table_schema = 'cpat'
              AND table_name = 'alembic_version'
            """
        )
        if not cur.fetchone():
            return
        cur.execute("SELECT version_num FROM cpat.alembic_version")
        versiones = [row[0] for row in cur.fetchall()]
        if versiones != [MARCA_DUMP_PRODUCCION]:
            return
        cur.execute(
            """
            SELECT 1
            FROM information_schema.columns
            WHERE table_schema = 'cpat'
              AND table_name = 'modulos'
              AND column_name = 'url_path'
            """
        )
        if cur.fetchone():
            return
        cur.execute(
            "UPDATE cpat.alembic_version SET version_num = %s WHERE version_num = %s",
            (REVISION_ESQUEMA_DEL_DUMP, MARCA_DUMP_PRODUCCION),
        )
        print(
            "El dump trae la marca 9611c2f091be sin el esquema desde la 167. "
            "Se vuelve a 30d97ecce7f6 para correr esas migraciones."
        )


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
