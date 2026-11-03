import os
import logging
from dotenv import load_dotenv
from rq import Worker, Queue

from backend.shared.redis_client import get_redis

logger = logging.getLogger(__name__)
load_dotenv()

listen = [os.getenv("QUEUE_NAME")]
conn = get_redis()

# Pasamos la conexión explícitamente a cada Queue
queues = [Queue(q_name, connection=conn) for q_name in listen]

# Pasamos la conexión explícitamente al Worker
worker = Worker(queues, connection=conn)
worker.work(with_scheduler=True)

logger.info(f"Worker: {worker}")
