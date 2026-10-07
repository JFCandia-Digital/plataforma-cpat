"""Estado del periodo de una institución. Misma respuesta que GET /estado-periodo
(administracion/models/db_manager_periods.py::PeriodStatus), sin pasar por HTTP."""
import logging
from datetime import datetime

import pytz

from backend.shared.periodos import queries
from backend.shared.periodos.transacciones import transacciones_completas

logger = logging.getLogger(__name__)

TZ = pytz.timezone('Chile/Continental')
FORMATO_FECHA = '%Y-%m-%d %H:%M:%S'
MODULOS = ('caracterizacion', 'transacciones')
PERFIL_RESPONSABLE = '2'
ESTADO_EN_VALIDACION = 2

PERIODO_CERRADO = {
    'periodo_abierto': False,
    'periodo_id': None,
    'habilitado': False,
    'caracterizacion_completado': False,
    'transacciones': False,
    'transacciones_completado': False,
}


def caracterizacion_completa(cursor, oae_id: int) -> bool:
    """Todos los PA (Completado + Pendiente) de la institución están Completados."""
    try:
        cursor.execute(queries.contar_pa(oae_id, ['Completado', 'Pendiente']))
        total = cursor.fetchall()[0]['count']
        if total == 0:
            logger.info('No existen PA asociados a la institucion')
            return False
        cursor.execute(queries.contar_pa(oae_id, ['Completado']))
        completos = cursor.fetchall()[0]['count']
        return total == completos
    except Exception:
        logger.exception('Error al consultar procedimientos administrativos')
        return False


def estado_periodo(cursor, oae_id: int, modulo: str, rut=None,
                   headers=None, ahora: datetime | None = None) -> tuple[dict, int]:
    """
    Devuelve (respuesta, status_code) igual que /estado-periodo.

    `headers` se usa para marcar primer_ingreso cuando el perfil es 2
    (oae y perfil del header, como en el endpoint).
    """
    if modulo not in MODULOS:
        return {'modulo': [f'Debe ser uno de: {", ".join(MODULOS)}.']}, 400

    cursor.execute(queries.institucion(oae_id))
    if not cursor.fetchone():
        return {'oae_id': [f'No existe la institucion con el id {oae_id}.']}, 404

    hoy = (ahora or datetime.now(TZ)).strftime(FORMATO_FECHA)
    cursor.execute(queries.periodo_vigente(hoy))
    periodo = cursor.fetchone()
    if not periodo:
        return dict(PERIODO_CERRADO), 200
    periodo = dict(periodo)

    cursor.execute(queries.periodo_institucion(periodo['periodo_id'], oae_id))
    periodo_oae = cursor.fetchone()
    if not periodo_oae:
        return dict(PERIODO_CERRADO), 200

    vencido = periodo['fecha_fin'] < datetime.strptime(hoy, FORMATO_FECHA)
    if (vencido and not periodo.get('excepcion')) \
            or (periodo.get('excepcion') and not periodo_oae.get('habilitado')):
        return dict(PERIODO_CERRADO), 200

    cursor.execute(queries.estado_periodo_institucion(periodo['periodo_id'], oae_id))
    estado = cursor.fetchone()

    headers = headers or {}
    if headers.get('perfil') == PERFIL_RESPONSABLE and rut is not None:
        cursor.execute(queries.marcar_primer_ingreso(rut, headers.get('oae'), headers.get('perfil')))

    periodo.update(estado)
    periodo['transacciones_completado'] = transacciones_completas(cursor, oae_id)
    periodo['caracterizacion_completado'] = caracterizacion_completa(cursor, oae_id)

    if modulo == 'transacciones':
        periodo['periodo_abierto'] = bool(periodo['transacciones'] and estado['habilitado'])
        return periodo, 200

    cursor.execute(queries.preguntas_habilitadas(periodo['periodo_id']))
    periodo['preguntas_habilitadas'] = (
        [row['id_pregunta'] for row in cursor.fetchall()] if estado['habilitado'] else []
    )

    if periodo.get('perfil_cierre') == 1:
        cursor.execute(queries.cumplimiento(oae_id))
        periodo['perfil_cierre'] = 2 if cursor.fetchone() else 3
    if periodo.get('estado_id') == ESTADO_EN_VALIDACION:
        periodo['habilitado'] = False

    return periodo, 200


def obtener_estado_periodo(oae_id: int, modulo: str, rut=None, headers=None) -> tuple[dict, int]:
    """Igual que estado_periodo, abriendo su propia conexión."""
    from backend.shared.db_connector.connector import DbConnector

    with DbConnector() as cursor:
        return estado_periodo(cursor, oae_id, modulo, rut=rut, headers=headers)
