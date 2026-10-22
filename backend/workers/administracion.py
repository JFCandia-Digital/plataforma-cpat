import os
import sys
import redis
import logging
from dotenv import load_dotenv
from rq import Worker, Queue
#, Connection)
#from app.scripts.code_generator import iterate_insertion_codes

logger = logging.getLogger(__name__)

# RQ no configura logging de la aplicación: se habilitan los INFO de bussines de caracterización
# (tarea nocturna, carga CTD) y de administración (tarea histórico, cierre de periodo)
# para que salgan en stdout / logs del contenedor
for _nombre in ('backend.modules.caracterizacion.bussines', 'backend.modules.administracion'):
    _app_logger = logging.getLogger(_nombre)
    if not _app_logger.handlers:
        _handler = logging.StreamHandler()
        _handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(name)s | %(message)s'))
        _app_logger.addHandler(_handler)
        _app_logger.setLevel(logging.INFO)
        # Evita duplicados si algún módulo llama logging.error() directo y Python auto-configura el root
        _app_logger.propagate = False

load_dotenv()

listen = [os.getenv('QUEUE_NAME','administracion_process')]
host   = os.getenv('REDIS_HOST','cpat-redis')
port   = os.getenv('REDIS_PORT',6379)

redis_url = f"redis://{host}:{port}"
conn = redis.from_url(redis_url)

# Pasamos la conexión explícitamente a cada Queue
queues = [Queue(q_name, connection=conn) for q_name in listen]

# Pasamos la conexión explícitamente al Worker
worker = Worker(queues, connection=conn)
worker.work(with_scheduler=True)

logger.info(f'Worker: {worker}')

 
 