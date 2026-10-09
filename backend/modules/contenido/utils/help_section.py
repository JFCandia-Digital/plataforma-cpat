import os, logging, logging.config, pytz
from backend.shared.db_connector.connector import DbConnector, Cache
from pypika import Order, Schema
from pypika import functions as fn, PostgreSQLQuery as Query

logger = logging.getLogger(__name__)




FIELDS_FOR_GET_FAQ = ['id',
                        'question',
                        'answer',
                        'is_active',
                    ]

HELP_DOC_KEY_NAME = os.getenv('HELP_DOC_KEY_NAME','id')


TIME_ZONE = os.getenv('TIME_ZONE','America/Santiago')
santiagoTz = pytz.timezone(TIME_ZONE) 

cpat = Schema('cpat')
docs = cpat.faq
periodos = cpat.periodos
recomendaciones = cpat.brechas_recomendaciones

cache = Cache(os.getenv('REDIS_HOST'),os.getenv('REDIS_PORT'),ttl=180,bd=10)

from enum import Enum

class Status(Enum):
    ok = "Ok"
    error = "Error"
    warning = "Warning"

def get_faq(**fields) -> list:
    """
    Obtiene unos o un documento de Ayuda
    """
    logger.info("Accediendo a la función get_faq()")

    query = Query.from_(docs).select(*FIELDS_FOR_GET_FAQ)

    if HELP_DOC_KEY_NAME in fields:
        query = query.where(docs.id==fields[HELP_DOC_KEY_NAME])

    query = query.orderby('orden', order=Order.asc)

    with DbConnector() as cursor:
        cursor.execute(query.get_sql())
        response = cursor.fetchall()

    return response


def insertar_faq(**fields) -> dict:
    """
    Inserta documento de Ayuda
    """
    try:
        orden_faq = (Query.from_(docs).select(fn.Max(docs.orden).as_('orden_faq')))
                    
        with DbConnector() as cursor:
            cursor.execute(orden_faq.get_sql())
            order_faq = cursor.fetchall()
        
        last_order_faq = (order_faq[0]['orden_faq'] + 1)
        """
        query = Query.into(docs).columns(*fields.keys()).insert(*fields.values()).returning(docs.id)
        """
        query = Query.into(docs).columns(
            docs.question,
            docs.answer,
            docs.is_active,
            docs.orden
        ).insert(
            fields['question'],
            fields['answer'],
            fields['is_active'],
            last_order_faq
        ).returning(docs.id)
    
        with DbConnector() as cursor:
            cursor.execute(query.get_sql())
            faqrow = cursor.fetchone()
            if cursor.rowcount == 0:
                response = {"status": Status.warning.value, "message": "faq no insertado", "data": None}
            else:
                cursor.connection.commit()
                response = {"status": Status.ok.value, "message": "", "data": {"id": faqrow['id']}}
    except Exception as e:
        logger.error(f"Error al insertar faq: {e}")
        response = {"status": Status.error.value, "message": "Error al insertar faq", "data": None}

    return response


def eliminar_faq(id_faq) -> dict:
    """
    Inserta documento de Ayuda
    """
    logger.info("Elimininando faq")
    try:
        query = Query.from_(docs).delete().where(docs.id == id_faq).returning(docs.id)
        with DbConnector() as cursor:
            cursor.execute(query.get_sql())
            if cursor.rowcount == 0:
                response = {"status": Status.warning.value, "message": "faq no eliminado", "data": None}
            else:
                cursor.connection.commit()
                response = {"status": Status.ok.value, "message": "", "data": {"id": cursor.fetchone()['id']}}
    except Exception as e:
        logger.error(f"Error al eliminar faq: {e}")
        response = {"status": Status.error.value, "message": "Error al eliminar faq", "data": None}

    return response


def actualizar_faq(id_faq, **fields) -> dict:
    """
    Inserta documento de Ayuda
    """
    logger.info("Actualizando faq")
    try:
        query = (Query.update(docs)
                .set(docs.question, fields.get('question'))
                .set(docs.answer, fields.get('answer'))
                .set(docs.is_active, bool(fields.get('is_active')))
                .where(docs.id == id_faq)
                .returning(docs.id))
        with DbConnector() as cursor:
            cursor.execute(query.get_sql())
            if cursor.rowcount == 0:
                response = {"status": Status.warning.value, "message": "faq no actualizado", "data": None}
            else:
                cursor.connection.commit()
                response = {"status": Status.ok.value, "message": "", "data": {"id": cursor.fetchone()['id']}}
    except Exception as e:
        logger.error(f"Error al actualizar faq: {e}")
        response = {"status": Status.error.value, "message": "Error al actualizar faq", "data": None}

    return response

def actualizar_orden_faq(data_orden) -> dict:
    """
    Actualiza orden faq
    """
    logger.info("Actualizando orden faq")
    try:
        with DbConnector() as cursor:
            orden = 1
            for item in data_orden:
                query = (Query.update(docs)
                         .set(docs.orden, orden)
                         .where(docs.id == item['id']))
                cursor.execute(query.get_sql())
                orden += 1
        response = {"status": Status.ok.value, "message": "", "data": []}
    except Exception as e:
        logger.error(f"Error al actualizar faq: {e}")
        response = {"status": Status.error.value, "message": "Error al actualizar faq", "data": None}

    return response


def obtener_faq(id_faq) -> dict:
    """
    Obtener documento de Ayuda
    """
    logger.info("Obtener faq")
    try:
        query = Query.from_(docs).select('*').where(docs.id == id_faq)
        with DbConnector() as cursor:
            cursor.execute(query.get_sql())
            if cursor.rowcount == 0:
                response = {"status": Status.warning.value, "message": "faq no obtenido", "data": None}
            else:
                data = cursor.fetchall()
                response = {"status": Status.ok.value, "message": "", "data": data}
    except Exception as e:
        logger.error(f"Error al obtener faq: {e}")
        response = {"status": Status.error.value, "message": "Error al obtener faq", "id": None}

    return response

def obtener_notificacion_programada() -> dict:
    logger.info("Obtener periodos")
    import datetime
    try:
        fecha_inicio = datetime.datetime.now(santiagoTz)
        fecha_fin = fecha_inicio.replace(hour=23, minute=59, second=59, microsecond=59)
        query = Query.from_(periodos).select('*').where(periodos.fecha_inicio >= fecha_inicio)\
            .where(periodos.fecha_inicio <= fecha_fin)
        with DbConnector() as cursor:
            cursor.execute(query.get_sql())
            if cursor.rowcount == 0:
                response = {"status": "Error", "message": "periodos no obtenidos", "data": None}
            else:
                data = cursor.fetchall()
                response = {"status": "Ok", "message": "", "data": data}
    except Exception as e:
        logger.error(f"Error al obtener Periodos: {e}")
        response = {"status": "Error", "message": "Error al obtener periodos", "data": None}
    return response


FIELDS_FOR_GET_MANUALS = ['id',
                          'name',
                          'doc_type',
                          'size_mb',
                          'is_active',
                        ]
MANUAL_KEY_NAME = os.getenv('MANUAL_KEY_NAME','id')
manuals = cpat.manuales

def get_manuals(**fields) -> list:
    """
    Obtiene unos o un documento de Ayuda
    """
    logger.info("Accediendo a la función get_manuals()")

    query = Query.from_(manuals).select(*FIELDS_FOR_GET_MANUALS)

    if MANUAL_KEY_NAME in fields:
        query = query.where(manuals.id==fields[MANUAL_KEY_NAME])

    with DbConnector() as cursor:
        cursor.execute(query.get_sql())
        response = cursor.fetchall()

    return response


FIELDS_FOR_GET_HELP_DESK = ['id',
                          'title',
                          'content',
                          'is_active']
help_desk = cpat.help_desk

def get_help_desk():
    """
    Obtiene unos o un documento de Ayuda
    """
    logger.info("Accediendo a la función get_help_desk()")


    query = Query.from_(help_desk).select(*FIELDS_FOR_GET_HELP_DESK)


    with DbConnector() as cursor:
        cursor.execute(query.get_sql())
        response = cursor.fetchall()

    return response

#BRECHAS
def obtener_recomendaciones(id_recomendaciones=None) -> dict:
    """
    Obtener recomendaciones
    """
    logger.info("Obtener brechas recomendaciones por id o todas")
    try:
        query = Query.from_(recomendaciones).select('*')
        if id_recomendaciones is not None:
            query = query.where(recomendaciones.id == id_recomendaciones)
        with DbConnector() as cursor:
            cursor.execute(query.get_sql())
            if cursor.rowcount == 0:
                response = {"status": Status.warning.value, "message": "recomendaciones no obtenidas", "data": None}
            else:
                data = cursor.fetchall()
                response = {"status": Status.ok.value, "message": "", "data": data}
    except Exception as e:
        logger.error(f"Error al obtener recomendaciones: {e}")
        response = {"status": Status.error.value, "message": "Error al obtener recomendaciones", "id": None}

    return response

def update_brechas_recomendacion(id_recomendacion, **fields) -> dict:
    """
    Actualiza tabla brecha recomendaciones
    """
    logger.info("Actualizando brecha_recomendaciones")
    try:
        query = (Query.update(recomendaciones).set(recomendaciones.label, fields.get('label'))
                .set(recomendaciones.estandar, fields.get('estandar'))
                .set(recomendaciones.recomendacion, fields.get('recomendacion'))
                .set(recomendaciones.fecha_actualizacion, fn.Now())
                .where(recomendaciones.id == id_recomendacion)
                .returning(recomendaciones.id))

        with DbConnector() as cursor:
            cursor.execute(query.get_sql())
            if cursor.rowcount == 0:
                response = {"status": Status.warning.value,
                            "message": "brechas recomendaciones no actualizado", "data": None}
            else:
                cursor.connection.commit()
                response = {"status": Status.ok.value, "message": "", "data": {"id": cursor.fetchone()['id']}}
    except Exception as e:
        logger.error(f"Error al actualizar brechas recomendaciones: {e}")
        response = {"status": Status.error.value,
                    "message": "Error al actualizar brechas recomendaciones", "data": None}

    return response