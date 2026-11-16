import os
import logging
from dotenv import load_dotenv
from rq import Queue

from backend.shared.redis_client import get_redis
from backend.shared.rq_tracing import TracedWorker

logger = logging.getLogger(__name__)

# Este codigo escucha la cola de Redis (QUEUE_NAME) para buscar trabajos pendientes.

load_dotenv()

listen = [os.getenv("QUEUE_NAME", "auditoria")]
# RQ guarda el cuerpo del job en pickle. decode_responses lo rompe al leerlo.
conn = get_redis(decode_responses=False)

if __name__ == "__main__":
    logger.info("Iniciando Worker")
    queues = [Queue(q_name, connection=conn) for q_name in listen]
    worker = TracedWorker(queues, connection=conn)
    worker.work()
