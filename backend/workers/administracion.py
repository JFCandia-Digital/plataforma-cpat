import os
import logging
from dotenv import load_dotenv
from rq import Queue

from backend.shared.otel_log_context import OtelContextFilter
from backend.shared.redis_client import get_redis
from backend.shared.rq_tracing import TracedWorker
from backend.shared.tareas_programadas import registrar_proceso_terminado

logger = logging.getLogger(__name__)

# RQ no configura logging de la aplicación: se habilitan los INFO de bussines de caracterización
# (tarea nocturna, carga CTD) y de administración (tarea histórico, cierre de periodo)
# para que salgan en stdout / logs del contenedor
for _nombre in ("backend.modules.caracterizacion.bussines", "backend.modules.administracion"):
    _app_logger = logging.getLogger(_nombre)
    if not _app_logger.handlers:
        _handler = logging.StreamHandler()
        _handler.addFilter(OtelContextFilter())
        _handler.setFormatter(
            logging.Formatter(
                "%(asctime)s %(levelname)s %(name)s | trace_id=%(otelTraceID)s span_id=%(otelSpanID)s | %(message)s"
            )
        )
        _app_logger.addHandler(_handler)
        _app_logger.setLevel(logging.INFO)
        # Evita duplicados si algún módulo llama logging.error() directo y Python auto-configura el root
        _app_logger.propagate = False

load_dotenv()

listen = [os.getenv("QUEUE_NAME", "administracion_process")]
# RQ guarda el cuerpo del job en pickle. decode_responses decodifica eso como
# texto y el primer HGETALL revienta. La API puede seguir con el default.
conn = get_redis(decode_responses=False)

# Pasamos la conexión explícitamente a cada Queue
queues = [Queue(q_name, connection=conn) for q_name in listen]

# Pasamos la conexión explícitamente al Worker. Si el proceso que corre un job muere (timeout con el
# proceso bloqueado, OOM), registrar_proceso_terminado deja la tarea programada como Error en la BD
worker = TracedWorker(queues, connection=conn, work_horse_killed_handler=registrar_proceso_terminado)
worker.work(with_scheduler=True)

logger.info(f"Worker: {worker}")
