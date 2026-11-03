import os
import logging
from rq import Worker, Queue, Connection
from backend.app import create_app
from backend.shared.redis_client import get_redis

logger = logging.getLogger(__name__)

redis_conn = get_redis()

app = create_app()
app.app_context().push()

if __name__ == "__main__":
    queue_name = os.getenv("QUEUE_NAME", "reportes")
    logger.info(f"Escuchando la cola: {queue_name}")

    queue = Queue(queue_name, connection=redis_conn)
    with Connection(redis_conn):
        worker = Worker([queue])
        worker.work()
