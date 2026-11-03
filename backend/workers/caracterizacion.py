import os
import logging
from dotenv import load_dotenv
from rq import Queue

from backend.workers.sin_client_list import Worker

from backend.shared.redis_client import get_redis

logger = logging.getLogger(__name__)
load_dotenv()

listen = [os.getenv("QUEUE_NAME")]
# RQ guarda el cuerpo del job en pickle. decode_responses lo rompe al leerlo.
conn = get_redis(decode_responses=False)

# Pasamos la conexión explícitamente a cada Queue
queues = [Queue(q_name, connection=conn) for q_name in listen]

# Pasamos la conexión explícitamente al Worker
worker = Worker(queues, connection=conn)
worker.work(with_scheduler=True)

logger.info(f"Worker: {worker}")
