"""Registro en cpat.tareas_programadas de las tareas programadas de RQ.

Cada job programado es una fila: Pendiente al programarlo, En ejecución al
partir, Completada o Error al terminar, y Cancelada si se borra el job antes de
que corra. Una fila Pendiente con fecha_limite pasada es una tarea que no se
ejecutó; una que se queda En ejecución es una tarea interrumpida (por ejemplo,
el pod se reinició a mitad de camino).

El registro nunca detiene una tarea: si falla la escritura en la BD, se loguea
y la tarea sigue.
"""

from __future__ import annotations

import functools
import logging
import os
import uuid
from datetime import datetime

import pytz
from rq import get_current_job

from backend.shared.db_connector.connector import DbConnector

logger = logging.getLogger(__name__)

TAREA_HISTORICO = "tarea_programada_historico"
TAREA_NOCTURNA = "tarea_nocturna"
TAREA_CIERRE_PERIODO = "tarea_cierre_periodo"
TAREA_NOTIFICACION_APERTURA = "tarea_notificacion_apertura"

PENDIENTE = "Pendiente"
EN_EJECUCION = "En ejecución"
COMPLETADA = "Completada"
ERROR = "Error"
CANCELADA = "Cancelada"

LARGO_MAXIMO_DETALLE = 2000

_ZONA = pytz.timezone(os.getenv("TIME_ZONE", "Chile/Continental"))

_INSERTAR_PENDIENTE = """
    INSERT INTO cpat.tareas_programadas
        (nombre_tarea, descripcion, fecha_creacion, fecha_limite, fecha_actualizacion, estado, job_id)
    VALUES (%s, %s, %s, %s, %s, %s, %s)
"""

# Upsert: los jobs programados antes de este registro, o con la fila perdida, no tienen fila.
_MARCAR_EN_EJECUCION = """
    INSERT INTO cpat.tareas_programadas
        (nombre_tarea, descripcion, fecha_creacion, fecha_limite, fecha_actualizacion, estado, job_id, fecha_inicio)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT (job_id) DO UPDATE
    SET estado = EXCLUDED.estado,
        fecha_inicio = EXCLUDED.fecha_inicio,
        fecha_actualizacion = EXCLUDED.fecha_actualizacion,
        fecha_fin = NULL,
        detalle = NULL
"""

_FINALIZAR = """
    UPDATE cpat.tareas_programadas
    SET estado = %s, detalle = %s, fecha_fin = %s, fecha_actualizacion = %s
    WHERE job_id = %s
"""

# El handler del worker y el enqueue fallido solo cierran filas que no terminaron.
_MARCAR_ERROR = """
    UPDATE cpat.tareas_programadas
    SET estado = %s, detalle = %s, fecha_fin = %s, fecha_actualizacion = %s
    WHERE job_id = %s AND estado IN (%s, %s)
"""

# Solo se cancela lo que no alcanzó a correr.
_MARCAR_CANCELADA = """
    UPDATE cpat.tareas_programadas
    SET estado = %s, fecha_actualizacion = %s
    WHERE job_id = %s AND estado = %s
"""


def _texto_fecha(fecha: datetime | None = None) -> str:
    """
    Fecha en hora de Chile como texto ISO con offset. Las columnas son timestamp sin zona: Postgres
    descarta el offset del texto y guarda la hora de Chile, igual que el resto de la tabla.
    Un datetime de psycopg2 con zona se convertiría con la zona de la sesión (UTC).
    """
    if fecha is None:
        fecha = datetime.now(_ZONA)
    elif fecha.tzinfo is None:
        fecha = _ZONA.localize(fecha)
    else:
        fecha = fecha.astimezone(_ZONA)
    return fecha.isoformat()


def describir_error(error: BaseException) -> str:
    """Tipo y mensaje de la excepción, recortado al largo que se guarda en detalle"""
    texto = f"{type(error).__name__}: {error}".strip()
    return texto[:LARGO_MAXIMO_DETALLE]


def _ejecutar(sql: str, params: tuple, accion: str) -> bool:
    try:
        with DbConnector() as cursor:
            cursor.execute(sql, params)
        return True
    except Exception:
        logger.exception(f"Registro de tareas programadas: no se pudo {accion}")
        return False


def registrar_pendiente(job_id: str, nombre_tarea: str, descripcion: str | None, fecha_limite: datetime | None) -> bool:
    ahora = _texto_fecha()
    return _ejecutar(
        _INSERTAR_PENDIENTE,
        (nombre_tarea, descripcion, ahora, _texto_fecha(fecha_limite), ahora, PENDIENTE, job_id),
        "registrar la tarea pendiente",
    )


def marcar_en_ejecucion(job_id: str, nombre_tarea: str, descripcion: str | None = None) -> bool:
    ahora = _texto_fecha()
    return _ejecutar(
        _MARCAR_EN_EJECUCION,
        (nombre_tarea, descripcion, ahora, ahora, ahora, EN_EJECUCION, job_id, ahora),
        "marcar la tarea en ejecución",
    )


def marcar_completada(job_id: str) -> bool:
    ahora = _texto_fecha()
    return _ejecutar(_FINALIZAR, (COMPLETADA, None, ahora, ahora, job_id), "marcar la tarea completada")


def marcar_fallida(job_id: str, detalle: str) -> bool:
    """La ejecución terminó con error"""
    ahora = _texto_fecha()
    return _ejecutar(
        _FINALIZAR, (ERROR, detalle[:LARGO_MAXIMO_DETALLE], ahora, ahora, job_id), "marcar la tarea con error"
    )


def marcar_error(job_id: str, detalle: str) -> bool:
    """La tarea no pudo terminar (no se encoló o el proceso murió): cierra la fila si seguía abierta"""
    ahora = _texto_fecha()
    return _ejecutar(
        _MARCAR_ERROR,
        (ERROR, detalle[:LARGO_MAXIMO_DETALLE], ahora, ahora, job_id, PENDIENTE, EN_EJECUCION),
        "marcar la tarea con error",
    )


def marcar_cancelada(job_id: str) -> bool:
    return _ejecutar(_MARCAR_CANCELADA, (CANCELADA, _texto_fecha(), job_id, PENDIENTE), "marcar la tarea cancelada")


def programar(cola, fecha: datetime | None, func, *args, nombre_tarea: str, descripcion: str | None = None, **opciones):
    """
    Encola func para `fecha` (None: de inmediato) y registra la fila Pendiente con el mismo job_id.
    El job_id se genera antes para que la fila exista cuando el worker tome el job.
    `opciones` va tal cual a enqueue_at / enqueue (job_timeout, description...). Retorna el id del job.
    """
    job_id = str(uuid.uuid4())
    registrar_pendiente(job_id, nombre_tarea, descripcion, fecha)
    try:
        if fecha is None:
            job = cola.enqueue(func, *args, job_id=job_id, **opciones)
        else:
            job = cola.enqueue_at(fecha, func, *args, job_id=job_id, **opciones)
    except Exception as e:
        marcar_error(job_id, f"No se pudo programar: {describir_error(e)}")
        raise
    return job.id


def registrar_ejecucion(nombre_tarea: str, descripcion: str | None = None):
    """
    Decorador de la función de un job programado: marca la fila En ejecución al partir y Completada
    o Error al terminar. La excepción se relanza para que RQ también deje el job como fallido.
    Solo registra si el job actual es esta función: llamada fuera de RQ, o desde otro job, no toca
    la tabla. functools.wraps mantiene el nombre con que RQ busca la función, así que los jobs ya
    encolados también pasan por aquí.
    """

    def decorador(func):
        nombre_funcion = f"{func.__module__}.{func.__qualname__}"

        @functools.wraps(func)
        def envoltura(*args, **kwargs):
            job = get_current_job()
            job_id = job.id if job is not None and job.func_name == nombre_funcion else None
            if job_id:
                marcar_en_ejecucion(job_id, nombre_tarea, descripcion)
            try:
                resultado = func(*args, **kwargs)
            except BaseException as e:
                if job_id:
                    marcar_fallida(job_id, describir_error(e))
                raise
            if job_id:
                marcar_completada(job_id)
            return resultado

        return envoltura

    return decorador


def registrar_proceso_terminado(job, retpid, ret_val, rusage):
    """
    work_horse_killed_handler del worker de RQ. Corre en el proceso principal del worker cuando el
    proceso que ejecutaba el job murió (timeout con el proceso bloqueado, OOM o kill) sin alcanzar
    a registrar el fin.
    """
    marcar_error(job.id, f"El proceso del worker terminó durante la tarea (timeout u OOM); waitpid retornó {ret_val}")
