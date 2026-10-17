import logging
import os
from datetime import datetime, timedelta, time

import pytz
import redis
from rq import Queue, get_current_job
from rq.job import Job
from rq.registry import ScheduledJobRegistry

from backend.modules.caracterizacion.bussines.instituciones import carga_ctd_data
from backend.modules.caracterizacion.bussines.procedimientos_integracion import actualiza_procedimientos_integraciones

logger = logging.getLogger(__name__)

TAREA_NOCTURNA_HORA = int(os.getenv('TAREA_NOCTURNA_HORA', 2))
TAREA_NOCTURNA_TIMEOUT = int(os.getenv('TAREA_NOCTURNA_TIMEOUT', 7200))
TAREA_NOCTURNA_QUEUE = 'administracion_process'
TIME_ZONE = os.getenv('TIME_ZONE', 'Chile/Continental')
santiagoTz = pytz.timezone(TIME_ZONE)


def _obtener_cola():
    redis_url = f"redis://{os.getenv('REDIS_HOST', 'redis')}:{os.getenv('REDIS_PORT', '6379')}"
    conn = redis.from_url(redis_url)
    return Queue(TAREA_NOCTURNA_QUEUE, connection=conn)


def _nombre_funcion():
    return f'{ejecutar_tarea_nocturna.__module__}.{ejecutar_tarea_nocturna.__name__}'


def obtener_fecha_proxima_ejecucion():
    """ Próxima ocurrencia de TAREA_NOCTURNA_HORA en hora Chile (tz-aware) """
    ahora = datetime.now(santiagoTz)
    fecha = ahora.date() if ahora.hour < TAREA_NOCTURNA_HORA else ahora.date() + timedelta(days=1)
    return santiagoTz.localize(datetime.combine(fecha, time(hour=TAREA_NOCTURNA_HORA)))


def existe_tarea_nocturna(excluir_id=None):
    """
    Retorna el id de la tarea nocturna programada, o None si no existe.
    No se consideran las tareas en ejecución: al terminar se reprograman solas, y tras un reinicio del
    worker pueden quedar como 'started' sin estar corriendo, lo que impediría programar la siguiente.
    """
    cola = _obtener_cola()
    job_ids = ScheduledJobRegistry(queue=cola).get_job_ids()
    job_ids = [j_id for j_id in job_ids if j_id != excluir_id]
    if not job_ids:
        return None

    for job in Job.fetch_many(job_ids, connection=cola.connection):
        if job and job.func_name == _nombre_funcion():
            return job.id
    return None


def programar_tarea_nocturna(excluir_id=None):
    """ Programa la tarea nocturna si no existe una ya programada. Retorna el id del job """
    inicio = datetime.now(santiagoTz)
    logger.info(f"programar_tarea_nocturna: inicio {inicio.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    try:
        job_id = existe_tarea_nocturna(excluir_id=excluir_id)
        if job_id:
            logger.info(f'Tarea nocturna ya programada - id: {job_id}')
            return job_id

        fecha = obtener_fecha_proxima_ejecucion()
        job = _obtener_cola().enqueue_at(fecha, ejecutar_tarea_nocturna, job_timeout=TAREA_NOCTURNA_TIMEOUT)
        logger.info(f'Tarea nocturna programada para: {fecha} - id: {job.id}')
        return job.id
    finally:
        fin = datetime.now(santiagoTz)
        logger.info(f"programar_tarea_nocturna: fin {fin.strftime('%Y-%m-%d %H:%M:%S %Z')} - duración: {fin - inicio}")


def ejecutar_tarea_nocturna():
    """ Ejecuta la carga CTD y la integración de procedimientos, y se reprograma para la noche siguiente """
    resultado = {}
    job = get_current_job()
    try:
        try:
            logger.info('Tarea nocturna: inicio carga_ctd_data')
            resultado['ctd'] = carga_ctd_data(rut=None)
        except Exception as e:
            logger.exception(f'Tarea nocturna: error en carga_ctd_data: {e}')
            resultado['ctd'] = 'error'

        try:
            logger.info('Tarea nocturna: inicio actualiza_procedimientos_integraciones')
            actualiza_procedimientos_integraciones()
            resultado['integraciones'] = 'ok'
        except Exception as e:
            logger.exception(f'Tarea nocturna: error en actualiza_procedimientos_integraciones: {e}')
            resultado['integraciones'] = 'error'
    finally:
        try:
            programar_tarea_nocturna(excluir_id=job.id if job else None)
        except Exception as e:
            logger.exception(f'Tarea nocturna: no se pudo reprogramar: {e}')

    logger.info(f'Tarea nocturna finalizada: {resultado}')
    return resultado
