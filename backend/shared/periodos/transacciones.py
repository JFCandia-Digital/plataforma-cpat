"""Chequeos de completitud de transacciones. Port de administracion/models/extra_periods.py."""

import logging
from datetime import datetime

import pytz
from pypika import PostgreSQLQuery as Query, functions as fn, JoinType, Case

from backend.shared.periodos import tablas as t

logger = logging.getLogger(__name__)

TZ = pytz.timezone("Chile/Continental")
PREGUNTA_CANALES = 27
# canal de transacciones -> alternativa de la pregunta 27
ALTERNATIVA_POR_CANAL = {1: 98, 2: 99, 3: 100, 4: 101}


def meses_esperados(hoy: datetime | None = None) -> int:
    """Meses que debe traer el archivo: hasta el mes anterior (enero -> 12)."""
    mes = (hoy or datetime.now(TZ)).month
    return 12 if mes == 1 else mes - 1


def anio_transacciones(hoy: datetime | None = None) -> int:
    """En enero todavía se reporta el año anterior."""
    hoy = hoy or datetime.now(TZ)
    return hoy.year - 1 if hoy.month == 1 else hoy.year


def _count(cursor, subquery, alias: str) -> int:
    cursor.execute(Query.from_(subquery).select(fn.Count("*").as_(alias)).get_sql())
    return cursor.fetchall()[0][alias]


def pa_pendientes(cursor, oae_id: int) -> int:
    pa = t.procedimiento_administrativo
    sub = (
        Query.from_(pa)
        .select(pa.codigo_procedimiento)
        .where((pa.id_institucion == oae_id) & (pa.estado.isin(["Pendiente"])) & (pa.codigo_procedimiento.isnotnull()))
    )
    return _count(cursor, sub, "procedimientos_pendientes")


def archivos_transacciones(cursor, oae_id: int) -> int:
    at = t.archivo_transacciones
    sub = Query.from_(at).select(at.oae).where(at.oae == oae_id)
    return _count(cursor, sub, "file_trx")


def pa_completados_con_canal(cursor, oae_id: int) -> int:
    pa, r = t.procedimiento_administrativo, t.respuestas
    sub = (
        Query.from_(pa)
        .select(pa.codigo_procedimiento)
        .join(r)
        .on(pa.id == r.id_procedimiento)
        .where(
            (pa.id_institucion == oae_id)
            & (r.id_pregunta == PREGUNTA_CANALES)
            & (pa.estado.isin(["Completado"]))
            & (pa.codigo_procedimiento.isnotnull())
        )
    )
    return _count(cursor, sub, "total_procedimientos")


def transacciones_cargadas(cursor, oae_id: int, anio: int | None = None) -> int:
    trx, r, pa = t.transacciones, t.respuestas, t.procedimiento_administrativo
    alternativa = Case()
    for canal, alt in ALTERNATIVA_POR_CANAL.items():
        alternativa = alternativa.when(trx.canal == canal, alt)
    sub = (
        Query.from_(trx)
        .select(trx.codigo_procedimiento)
        .join(r, JoinType.left)
        .on((r.id_procedimiento == trx.id_procedimiento) & (r.id_alternativa == alternativa))
        .join(pa, JoinType.left)
        .on(pa.id == trx.id_procedimiento)
        .where(
            (trx.oae == oae_id)
            & (r.id_pregunta == PREGUNTA_CANALES)
            & (trx.anio == (anio or anio_transacciones()))
            & (pa.estado.isin(["Completado"]))
        )
    )
    return _count(cursor, sub, "total_transacciones")


def transacciones_completas(cursor, oae_id: int) -> bool:
    """Sin PA pendientes, con archivo cargado y una transacción por PA-canal y mes."""
    try:
        if pa_pendientes(cursor, oae_id) != 0:
            logger.info("Transacciones incompletas: hay PA pendientes")
            return False
        if archivos_transacciones(cursor, oae_id) == 0:
            logger.info("Transacciones incompletas: no hay archivo")
            return False
        esperadas = pa_completados_con_canal(cursor, oae_id) * meses_esperados()
        cargadas = transacciones_cargadas(cursor, oae_id)
        logger.info(f"Transacciones esperadas: {esperadas}, cargadas: {cargadas}")
        return esperadas == cargadas
    except Exception:
        logger.exception("Error al validar transacciones")
        return False
