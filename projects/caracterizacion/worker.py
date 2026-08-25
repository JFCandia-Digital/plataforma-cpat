import os
import sys
import redis
import logging
from dotenv import load_dotenv
from rq import Worker, Queue
sys.path.append("../../libs")

logger = logging.getLogger(__name__)
load_dotenv()

listen = [os.getenv('QUEUE_NAME')]
host   = os.getenv('REDIS_HOST')
port   = os.getenv('REDIS_PORT',6379)

redis_url = f"redis://{host}:{port}"
conn = redis.from_url(redis_url)

# Pasamos la conexión explícitamente a cada Queue
queues = [Queue(q_name, connection=conn) for q_name in listen]

# Pasamos la conexión explícitamente al Worker
worker = Worker(queues, connection=conn)
worker.work(with_scheduler=True)

logger.info(f'Worker: {worker}')