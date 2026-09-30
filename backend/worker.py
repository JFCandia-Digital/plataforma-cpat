"""Worker RQ: misma imagen. WORKER_MODULE=administracion|auditoria|caracterizacion|reporte"""

from __future__ import annotations

import os
import runpy

from backend.aws_env import prefer_access_keys


def main() -> None:
    prefer_access_keys()
    name = os.getenv("WORKER_MODULE", "administracion")
    allowed = {"administracion", "auditoria", "caracterizacion", "reporte"}
    if name not in allowed:
        raise SystemExit(f"WORKER_MODULE inválido: {name} ({sorted(allowed)})")
    runpy.run_module(f"backend.workers.{name}", run_name="__main__")


if __name__ == "__main__":
    main()
