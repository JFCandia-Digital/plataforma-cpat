from rq import Worker, Queue, Connection
from redis import Redis
from app.proxy import create_app
import os
import logging

logger = logging.getLogger(__name__)

redis_conn = Redis(host=os.getenv('REDIS_HOST', 'cpat-redis'), port=os.getenv('REDIS_PORT', 6379))

app = create_app()
app.app_context().push()

queue = Queue(os.getenv('QUEUE_NAME', 'reportes'), connection=redis_conn)

with Connection(redis_conn):
    worker = Worker([queue])
    worker.work()
