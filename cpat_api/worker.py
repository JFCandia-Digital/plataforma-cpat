"""Worker RQ: misma imagen. WORKER_MODULE=administracion|auditoria|caracterizacion|reporte"""

from __future__ import annotations

import os
import runpy


def main() -> None:
    name = os.getenv("WORKER_MODULE", "administracion")
    allowed = {"administracion", "auditoria", "caracterizacion", "reporte"}
    if name not in allowed:
        raise SystemExit(f"WORKER_MODULE inválido: {name} ({sorted(allowed)})")
    runpy.run_module(f"cpat_api.workers.{name}", run_name="__main__")


if __name__ == "__main__":
    main()
