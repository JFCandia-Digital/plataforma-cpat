"""Probe de los workers RQ.

Misma idea que el health de firma (ra-backend-values.yaml, probes L175-194):
falla si la dependencia no responde. Aquí es Valkey y un worker de este pod
con heartbeat reciente. Lo invocan liveness, readiness y startup.
"""

from __future__ import annotations

import socket
import sys
from datetime import datetime, timezone

from rq import Worker
from rq.defaults import DEFAULT_WORKER_TTL

from backend.shared.redis_client import get_redis

# RQ 1.15, en idle, hace heartbeat y después BLPOP de worker_ttl - 15
# (405 s con el default de 420). Recién al volver escribe last_heartbeat.
# 90 s lo declara muerto en ese primer ciclo y el liveness manda SIGTERM:
# el log dice "warm shut down requested" y el contenedor sale con código 0.
# La ventana tiene que cubrir ese BLPOP, más un margen.
VENTANA_SEGUNDOS = DEFAULT_WORKER_TTL + 60


def _reciente(momento: datetime | None) -> bool:
    if momento is None:
        return False
    if momento.tzinfo is None:
        momento = momento.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - momento).total_seconds() < VENTANA_SEGUNDOS


def main() -> int:
    try:
        conexion = get_redis()
        conexion.ping()
        propio = socket.gethostname()
        vivos = [
            worker
            for worker in Worker.all(connection=conexion)
            if worker.hostname == propio and _reciente(worker.last_heartbeat)
        ]
    except Exception as exc:
        print(f"worker_health: {exc}", file=sys.stderr)
        return 1
    if not vivos:
        print(f"worker_health: no hay worker RQ vivo en {socket.gethostname()}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
