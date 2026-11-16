import os
import logging
from rq import Queue

from backend.app import create_app
from backend.shared.redis_client import get_redis
from backend.shared.rq_tracing import TracedWorker

logger = logging.getLogger(__name__)

# RQ guarda el cuerpo del job en pickle. decode_responses lo rompe al leerlo.
redis_conn = get_redis(decode_responses=False)

app = create_app()
app.app_context().push()

if __name__ == "__main__":
    queue_name = os.getenv("QUEUE_NAME", "reportes")
    logger.info(f"Escuchando la cola: {queue_name}")

    queue = Queue(queue_name, connection=redis_conn)
    worker = TracedWorker([queue], connection=redis_conn)
    worker.work()
