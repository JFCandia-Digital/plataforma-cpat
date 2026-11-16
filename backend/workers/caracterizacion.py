import os
import logging
from dotenv import load_dotenv
from rq import Queue

from backend.shared.redis_client import get_redis
from backend.shared.rq_tracing import TracedWorker

logger = logging.getLogger(__name__)
load_dotenv()

listen = [os.getenv("QUEUE_NAME")]
# RQ guarda el cuerpo del job en pickle. decode_responses lo rompe al leerlo.
conn = get_redis(decode_responses=False)

# Pasamos la conexión explícitamente a cada Queue
queues = [Queue(q_name, connection=conn) for q_name in listen]

# Pasamos la conexión explícitamente al Worker
worker = TracedWorker(queues, connection=conn)
worker.work(with_scheduler=True)

logger.info(f"Worker: {worker}")
