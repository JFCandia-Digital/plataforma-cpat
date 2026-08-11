import os
import sys
import redis
import logging
from dotenv import load_dotenv

sys.path.append("..")
from rq import Worker, Queue, Connection

logger = logging.getLogger(__name__)

# Este codigo escucha la cola de Redis (QUEUE_NAME) para buscar trabajos pendientes.

load_dotenv("auditoria/.env")

listen = [os.getenv('QUEUE_NAME','auditoria')]
host   = os.getenv('REDIS_HOST','cpat-redis')
port   = os.getenv('REDIS_PORT',6379)

redis_url = f"redis://{host}:{port}"

conn = redis.from_url(redis_url)

if __name__ == '__main__':
	logger.info('Iniciando Worker')
	with Connection(conn):
		worker = Worker(list(map(Queue, listen)))
		worker.work()