from datetime import timedelta
import datetime
import logging
import os
from rq import Queue

from backend.shared.redis_client import get_redis
import pytz
from backend.modules.administracion.scripts.code_generator import (
    iterate_insertion_codes,
    llamada_servicio_notificaciones,
    tarea_programada_historico,
    obtener_fecha_dia_siguiente,
)
from backend.modules.administracion.utils.logger import logger_decorator
from backend.shared.tareas_programadas import (
    TAREA_CIERRE_PERIODO,
    TAREA_HISTORICO,
    TAREA_NOTIFICACION_APERTURA,
    marcar_cancelada,
    programar,
)
from rq.job import Job
from rq.registry import ScheduledJobRegistry, FailedJobRegistry, FinishedJobRegistry, StartedJobRegistry
import re

JOB_GESTOR_CODIGO_TIMEOUT = os.getenv("JOB_GESTOR_CODIGO_TIMEOUT", 3600)
COLA_ADMINISTRACION = "administracion_process"
NOMBRE_FUNCION_HISTORICO = "backend.modules.administracion.scripts.code_generator.tarea_programada_historico"
DESCRIPCION_HISTORICO = "Histórico CPAT diario: historico.f_guardado_historico()"


@logger_decorator
def create_cron_job(date, period_id):
    conn = get_redis()
    queue = Queue("administracion_process", connection=conn)
    logging.info("Creando un job")
    TIME_ZONE = os.getenv("TIME_ZONE", "Chile/Continental")
    santiagoTz = pytz.timezone(TIME_ZONE)
    fecha = santiagoTz.localize(date)
    job_id = programar(
        queue,
        fecha,
        iterate_insertion_codes,
        period_id,
        fecha.strftime("%Y-%m-%d %H:%M:%S"),
        nombre_tarea=TAREA_CIERRE_PERIODO,
        descripcion=f"Cierre del periodo {period_id}",
        description=f"iterate_insertion_codes(period_id={period_id})",
        job_timeout=JOB_GESTOR_CODIGO_TIMEOUT,
    )
    logging.info(f"Job Creado para {fecha}:")
    return job_id


def agregar_tarea_programada_notificaciones(notificacion_id, fecha, mes, nivel_notificacion):
    TIME_ZONE = os.getenv("TIME_ZONE", "Chile/Continental")
    santiagoTz = pytz.timezone(TIME_ZONE)
    fecha = santiagoTz.localize(fecha)
    date = datetime.datetime.now(santiagoTz) + datetime.timedelta(seconds=210)

    logging.info(f"La tarea fue programada para las Fecha {fecha}")
    logging.info(f"La fecha date es {date}")
    conn = get_redis()
    queue = Queue("administracion_process", connection=conn)
    job_id = programar(
        queue,
        fecha,
        llamada_servicio_notificaciones,
        notificacion_id,
        mes,
        nivel_notificacion,
        nombre_tarea=TAREA_NOTIFICACION_APERTURA,
        descripcion=f"Notificación de apertura del periodo ({mes})",
        job_timeout=JOB_GESTOR_CODIGO_TIMEOUT,
    )
    logging.info(f"Creando tarea programada envio notificacion creacion de periodo para la fecha {fecha}:")
    return job_id


def eliminar_tarea_programada_notificaciones(job_id):
    try:
        conn = get_redis(decode_responses=False)
        queue = Queue("administracion_process", connection=conn)
        job = queue.fetch_job(job_id)
        if job:
            logging.info(f"Eliminando tarea programada{job_id}:")
            job.delete()
            marcar_cancelada(job_id)
        return True
    except Exception as e:
        logging.error(f"Error al eliminar el job: {e}")
        return False


def _cola_administracion():
    # decode_responses=False: los registros de RQ se leen en pickle
    return Queue(COLA_ADMINISTRACION, connection=get_redis(decode_responses=False))


def ejecucion_primera_vez_historico():
    """Corre la tarea histórico ahora. Al correr, programa la del día siguiente si no hay una"""
    fecha_actual = datetime.datetime.now()
    job_id = programar(
        _cola_administracion(),
        None,
        tarea_programada_historico,
        nombre_tarea=TAREA_HISTORICO,
        descripcion=DESCRIPCION_HISTORICO,
        job_timeout=JOB_GESTOR_CODIGO_TIMEOUT,
    )
    logging.info(f"****************************")
    logging.info(f"Fecha: {fecha_actual} - id_tarea_nueva: {job_id}")
    return job_id


def existe_tarea_programada_historico(excluir_id=None):
    """Id de la tarea histórico ya programada (sin contar excluir_id), o None si no hay"""
    cola = _cola_administracion()
    job_ids = [j_id for j_id in ScheduledJobRegistry(queue=cola).get_job_ids() if j_id != excluir_id]
    if not job_ids:
        return None

    for job in Job.fetch_many(job_ids, connection=cola.connection):
        if job and job.func_name == NOMBRE_FUNCION_HISTORICO:
            return job.id
    return None


def agregar_tarea_programada_historico(excluir_id=None):
    """
    Programa la tarea histórico para mañana a las 05:00, hora de Chile, con su fila Pendiente.
    Si ya hay una programada no crea otra: así no quedan dos cadenas diarias.
    """
    job_id = existe_tarea_programada_historico(excluir_id=excluir_id)
    if job_id:
        logging.info(f"Tarea histórico ya programada - id: {job_id}")
        return job_id

    fecha_dia_siguiente = obtener_fecha_dia_siguiente()
    job_id = programar(
        _cola_administracion(),
        fecha_dia_siguiente,
        tarea_programada_historico,
        nombre_tarea=TAREA_HISTORICO,
        descripcion=DESCRIPCION_HISTORICO,
        job_timeout=JOB_GESTOR_CODIGO_TIMEOUT,
    )
    logging.info(f"****************************")
    logging.info(f"Tarea histórico programada para: {fecha_dia_siguiente} - id_tarea_nueva: {job_id}")
    return job_id


"""
def formatear_fecha(valor):
    if isinstance(valor, datetime.datetime):
        return valor.isoformat()
    if isinstance(valor, (int, float)):
        return datetime.datetime.fromtimestamp(valor).isoformat()
    return None
"""


def formatear_fecha(valor):
    """
    Toma el valor de Redis (UTC 15:24) y lo transforma
    a la hora local de Chile (12:24).
    """
    if valor is None:
        return None

    # 1. Definimos las zonas horarias
    utc = pytz.utc
    chile_tz = pytz.timezone("America/Santiago")

    dt = None

    # Caso A: Si es un objeto datetime (como t.created_at)
    if isinstance(valor, datetime.datetime):
        dt = valor
        if dt.tzinfo is None:
            # Etiquetamos el 15:24 como hora UTC
            dt = utc.localize(dt)

    # Caso B: Si es un timestamp numérico (como en tareas programadas)
    elif isinstance(valor, (int, float)):
        dt = datetime.datetime.fromtimestamp(valor, tz=utc)

    # Caso C: Si es un string ISO (el ejemplo que me pasaste)
    elif isinstance(valor, str):
        try:
            dt = datetime.datetime.fromisoformat(valor)
            if dt.tzinfo is None:
                dt = utc.localize(dt)
        except ValueError:
            return valor

    if dt:
        return dt.astimezone(chile_tz).isoformat()

    return None


def mostrar_tareas_programadas():
    conn = get_redis(decode_responses=False)
    cola = Queue("administracion_process", connection=conn)
    nombre_script = {
        "backend.modules.administracion.scripts.code_generator.tarea_programada_historico": "Tarea Histórico",
        "backend.modules.administracion.scripts.code_generator.iterate_insertion_codes": "Tarea Cierre Periodo",
        "backend.modules.caracterizacion.bussines.tarea_nocturna.ejecutar_tarea_nocturna": "Tarea Nocturna CTD/Integraciones",
    }

    mapa_ids = {}
    for j_id in StartedJobRegistry(queue=cola).get_job_ids():
        mapa_ids[j_id] = "en_ejecucion"
    for j_id in ScheduledJobRegistry(queue=cola).get_job_ids():
        mapa_ids[j_id] = "programada"
    for j_id in FinishedJobRegistry(queue=cola).get_job_ids():
        mapa_ids[j_id] = "ejecutada"
    for j_id in FailedJobRegistry(queue=cola).get_job_ids():
        mapa_ids[j_id] = "fallida"
    for t in cola.jobs:
        mapa_ids[t.id] = "en_espera"

    tareas = []
    reg_sched = ScheduledJobRegistry(queue=cola)

    for j_id, estado in mapa_ids.items():
        t = cola.fetch_job(j_id)
        if not t:
            continue

        # ESTANDARIZACIÓN TOTAL:
        # Todos los objetos tienen exactamente las mismas llaves
        tarea = {
            "id": j_id,
            "nombre": nombre_script.get(t.func_name, t.func_name),
            "estado": estado,
            "fecha_creacion": formatear_fecha(t.created_at),
            "fecha_evento": None,  # Fecha principal (fin, fallo o programada)
            "info_extra": None,  # Para errores o datos específicos
        }

        if estado == "en_ejecucion":
            tarea["fecha_evento"] = formatear_fecha(t.started_at)
            tarea["info_extra"] = "Procesando en el worker..."

        elif estado == "programada":
            tarea["fecha_evento"] = formatear_fecha(reg_sched.get_expiration_time(t))

        elif estado == "ejecutada":
            tarea["fecha_evento"] = formatear_fecha(t.ended_at)

        elif estado == "fallida":
            tarea["fecha_evento"] = formatear_fecha(t.ended_at)
            tarea["info_extra"] = str(t.exc_info).split("\n")[-1] if t.exc_info else "Error"

        elif estado == "en_espera":
            tarea["fecha_evento"] = formatear_fecha(t.enqueued_at)

        tareas.append(tarea)

    return {"fecha_consulta": datetime.datetime.now().isoformat(), "data": tareas}


def eliminar_tarea_programada_por_id(id):
    conn = get_redis(decode_responses=False)
    cola = Queue("administracion_process", connection=conn)

    tarea = cola.fetch_job(id)

    if tarea:
        tarea.delete()
        marcar_cancelada(id)
        return {"message": "Tarea eliminada", "id": id, "status": 200}

    return {"message": "Tarea no encontrada", "id": id, "status": 400}


def obtener_estado_tarea_programada_historico():
    try:
        conn = get_redis(decode_responses=False)
        cola = Queue("administracion_process", connection=conn)
        nombre_script = NOMBRE_FUNCION_HISTORICO

        reg_sched = ScheduledJobRegistry(queue=cola)
        reg_started = StartedJobRegistry(queue=cola)
        # job_ids = reg_sched.get_job_ids()
        job_ids = reg_sched.get_job_ids() + reg_started.get_job_ids()

        if not job_ids:
            return False, 200
        else:
            jobs = Job.fetch_many(job_ids, connection=cola.connection)

            for t in jobs:
                if t and t.func_name == nombre_script:
                    return True, 200

            return False, 200
    except Exception as e:
        logging.info(f"Error: {e}")
        return False, 500
