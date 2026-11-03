"""Worker RQ que arranca aunque Valkey niegue CLIENT LIST.

RQ 1.15.1 (rq/worker.py, rama prepare_for_work) llama CLIENT SETNAME dentro
de un try y CLIENT LIST en el else. SETNAME está en @connection y el ACL
`+@all -@dangerous +info` lo deja pasar. LIST está en @dangerous: Valkey
responde NoPermissionError y, como esa llamada quedó fuera del try, el
proceso muere antes de work().

prepare_for_work=False salta las dos llamadas. Hostname y pid se reponen
porque register_birth y worker_health los leen. La IP queda "unknown":
`rq info` no muestra la dirección de estos workers. En 1.15.1 CLIENT LIST
solo se usa para eso.

Cert usa el mismo worker contra un Redis que sí acepta LIST. Esta clase
también lo omite. El heartbeat, las colas y los jobs no cambian.
"""

from __future__ import annotations

import os
import socket

from rq import Worker as RQWorker


class Worker(RQWorker):
    def __init__(self, queues, *args, **kwargs):
        kwargs["prepare_for_work"] = False
        super().__init__(queues, *args, **kwargs)
        self.hostname = socket.gethostname()
        self.pid = os.getpid()
        self.ip_address = "unknown"
