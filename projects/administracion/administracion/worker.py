import os
import redis
import logging
import sys
sys.path.append("..")
from app.scripts.code_generator import iterate_insertion_codes
from rq import Worker, Queue, Connection
import newrelic.agent

logger = logging.getLogger(__name__)

listen = [os.getenv('QUEUE_NAME', 'administracion_process')]

host = os.getenv('REDIS_HOST','redis')
port = os.getenv('REDIS_PORT','6379')

redis_url = f"redis://{host}:{port}"
conn = redis.from_url(redis_url)

if __name__ == '__main__':
    newrelic.agent.initialize()
    logger.info('Iniciando Worker')
    with Connection(conn):
        worker = Worker(list(map(Queue, listen)))
        worker.work(with_scheduler=True)
    logger.info(f'Worker: {worker}')


 
 