import os
import logging
from dotenv import load_dotenv
from rq import Queue, Connection

from backend.workers.sin_client_list import Worker

from backend.shared.redis_client import get_redis

logger = logging.getLogger(__name__)

# Este codigo escucha la cola de Redis (QUEUE_NAME) para buscar trabajos pendientes.

load_dotenv()

listen = [os.getenv("QUEUE_NAME", "auditoria")]
# RQ guarda el cuerpo del job en pickle. decode_responses lo rompe al leerlo.
conn = get_redis(decode_responses=False)

if __name__ == "__main__":
    logger.info("Iniciando Worker")
    with Connection(conn):
        worker = Worker(list(map(Queue, listen)))
        worker.work()
