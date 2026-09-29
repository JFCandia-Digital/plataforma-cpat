#!/usr/bin/env python3
"""Aplica las migraciones de cpat-database (alembic upgrade head).

Usa DB_HOST, DB_PORT, DB_USER, DB_PASS y DB_DATABASE.
No imprime la clave. No corre al arrancar el proceso del API:
lo llama scripts/dev_up.py en el notebook y el workflow de cert antes del deploy.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def database_dir() -> Path:
    explicit = (os.environ.get("CPAT_DATABASE_DIR") or "").strip()
    if explicit:
        path = Path(explicit).expanduser()
    else:
        path = ROOT.parent / "cpat-database"
    if not (path / "alembic.ini").is_file():
        raise SystemExit(
            "No encuentro cpat-database (falta alembic.ini).\n"
            "  Clónalo al lado de este repo o define CPAT_DATABASE_DIR."
        )
    return path


def main() -> int:
    missing = [name for name in ("DB_HOST", "DB_USER", "DB_PASS", "DB_DATABASE") if not (os.environ.get(name) or "").strip()]
    if missing:
        print("Faltan variables para migrar: " + ", ".join(missing), file=sys.stderr)
        return 1
    db = database_dir()
    env = os.environ.copy()
    env.setdefault("DB_PORT", "5432")
    env.setdefault("TARGET_SCHEMA", "cpat")
    print(f"alembic upgrade head · {db} · host {env['DB_HOST']} (sin imprimir la clave)")
    proc = subprocess.run(
        [sys.executable, "-m", "alembic", "-c", str(db / "alembic.ini"), "upgrade", "head"],
        cwd=str(db),
        env=env,
    )
    if proc.returncode != 0:
        print("alembic upgrade head falló. El API no se tocó.", file=sys.stderr)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
