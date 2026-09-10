import os
import logging
from redis import Redis
from rq import Worker, Queue, Connection
from cpat_api.app import create_app

logger = logging.getLogger(__name__)

host = os.getenv('REDIS_HOST', 'cpat-redis')
port = int(os.getenv('REDIS_PORT', 6379))
redis_conn = Redis(host=host, port=port)

app = create_app()
app.app_context().push()

if __name__ == '__main__':
    queue_name = os.getenv('QUEUE_NAME', 'reportes')
    logger.info(f"Escuchando la cola: {queue_name}")
    
    queue = Queue(queue_name, connection=redis_conn)
    with Connection(redis_conn):
        worker = Worker([queue])
        worker.work()