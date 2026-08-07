import logging
from typing import Dict
from db_connector.connector import DbConnector
from pypika import Query, Schema

logger = logging.getLogger(__name__)

scheme = Schema('cpat')

def get_alternative_labels_dict() -> Dict[int, str]:
    """
    Get all alternative labels from the CPAT database.

    :param ids: The list of alternative ids.
    :return: The list of alternative labels.
    """
    alternativas = scheme.alternativas
    query = Query.from_(alternativas).select(alternativas.id_alternativa, alternativas.labels)

    with DbConnector() as cursor:
        try:
            cursor.execute(query.get_sql())
            result = cursor.fetchall() or []
            return { row['id_alternativa']: row['labels'] for row in result }
        except Exception as e:
            logger.error(f'Error al obtener alternativas: {e}')
            result = {}
        return result


def get_questions_dict() -> Dict[int, str]:
    """
    Get all questions from the CPAT database.

    :param ids: The list of question ids.
    :return: The list of questions.
    """
    preguntas = scheme.preguntas
    query = Query.from_(preguntas).select(preguntas.id_pregunta, preguntas.pregunta)

    with DbConnector() as cursor:
        try:
            cursor.execute(query.get_sql())
            result = cursor.fetchall() or []
            return { row['id_pregunta']: row['pregunta'] for row in result }
        except Exception as e:
            logger.error(f'Error al obtener preguntas: {e}')
            result = {}
        return result


def get_record_raw_data(audit_record_id: int) -> dict:
    '''
    Get the raw data for the audit record.

    Returns:
        A dict with the raw data of the audit record
    '''
    logger.info('Construyendo query para obtener datos de auditoria.')

    auditoria = scheme.auditoria
    query = Query.from_(auditoria).select(auditoria.detalle).where(auditoria.id == audit_record_id)

    with DbConnector() as cursor:
        try:
            cursor.execute(query.get_sql())
            result = cursor.fetchone()['detalle']
        except Exception as e:
            logger.error(f'Error al obtener datos de auditoria: {e}')
            result = {}
        return result


def get_institutions_ids_dict() -> Dict[int, str]:
    """
    Get all institutions ids from the CPAT database.

    :param ids: The list of institution ids.
    :return: The list of institutions ids and its descriptions.
    """
    instituciones = scheme.instituciones
    query = Query.from_(instituciones).select(instituciones.id, instituciones.descripcion)

    with DbConnector() as cursor:
        try:
            cursor.execute(query.get_sql())
            result = cursor.fetchall() or []
            return { row['id']: row['descripcion'] for row in result }
        except Exception as e:
            logger.error(f'Error al obtener instituciones: {e}')
            result = {}
        return result


def get_profile_ids_dict() -> Dict[int, str]:
    """
    Get all profiles ids from the CPAT database.

    :param ids: The list of profile ids.
    :return: The list of profiles ids.
    """
    perfiles = scheme.perfiles
    query = Query.from_(perfiles).select(perfiles.id, perfiles.nombre)

    with DbConnector() as cursor:
        try:
            cursor.execute(query.get_sql())
            result = cursor.fetchall() or []
            return { row['id']: row['nombre'] for row in result }
        except Exception as e:
            logger.error(f'Error al obtener perfiles: {e}')
            result = {}
        return result


def get_estados_dict() -> Dict[int, str]:
    """
    Get all estados from the CPAT database.

    :param ids: The list of estados ids.
    :return: The list of estados.
    """
    estados = scheme.estado_periodos
    query = Query.from_(estados).select(estados.id, estados.estado)

    with DbConnector() as cursor:
        try:
            cursor.execute(query.get_sql())
            result = cursor.fetchall() or []
            return { row['id']: row['estado'] for row in result }
        except Exception as e:
            logger.error(f'Error al obtener estados: {e}')
            result = {}
        return result
