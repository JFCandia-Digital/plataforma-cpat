import os,json
import logging,yaml, logging.config
from backend.shared.db_connector.connector import DbConnector, Cache
from pypika import Schema
from pypika import PostgreSQLQuery as Query
import pytz
from datetime import datetime, date
from psycopg2.errors import UniqueViolation
from backend.modules.contenido.models.errors import Duplicated, IdNotFound

logger = logging.getLogger(__name__)

FIELDS_FOR_GET_HELP_DOCS = ['id',
                            'module',
                            'section',
                            'title',
                            'is_active',
                            'content',
                            'last_update',
                            'updated_by']

HELP_DOC_KEY_NAME = os.getenv('HELP_DOC_KEY_NAME','id')


TIME_ZONE = os.getenv('TIME_ZONE','America/Santiago')
santiagoTz = pytz.timezone(TIME_ZONE) 

cpat = Schema('cpat')
docs = cpat.doc_ayuda

cache = Cache(os.getenv('REDIS_HOST'),os.getenv('REDIS_PORT'),ttl=180,bd=10)


def get_help_document(**fields) -> list:
    """
    Obtiene unos o un documento de Ayuda
    """
    logger.info("Accediendo a la función get_help_document()")

    # Cache: se escribe help_doc_{id}, no id_*. Un scan id_* envenena items[0]=None.
    # all_objects = []
    # try:
    #     client = cache.r
    #     if client is not None:
    #         for key in client.scan_iter("help_doc_*"):
    #             item = cache.get_dict(key)
    #             if isinstance(item, dict) and item.get("title") is not None:
    #                 all_objects.append(item)
    # except Exception:
    #     logger.exception("Cache help_doc scan")

    # if len(all_objects) > 0 and HELP_DOC_KEY_NAME not in fields:
    #     logger.info(f"Cache hit")
    #     return all_objects


    # if HELP_DOC_KEY_NAME in fields:
    #     cached = cache.get_dict(f"help_doc_{fields[HELP_DOC_KEY_NAME]}")
    #     if isinstance(cached, dict) and cached.get("title") is not None:
    #         return [cached]

    query = Query.from_(docs).select(*FIELDS_FOR_GET_HELP_DOCS)

    if HELP_DOC_KEY_NAME in fields:
        query = query.where(docs.id==fields[HELP_DOC_KEY_NAME])

    with DbConnector() as cursor:
        cursor.execute(query.get_sql())
        response = cursor.fetchall()
        for help_doc in response: # save to cache
            cache.set_dict(f"help_doc_{help_doc[HELP_DOC_KEY_NAME]}", help_doc)

    return response


def upsert_help_doc(sec_info, document, update=False):
    """
    Crea o actualiza un documento. El comportamiento depende de la variable "update"
    """

    logger.info("Insertando documento de Ayuda")

    query = create_update(sec_info,document) if update \
            else create_insert(document, sec_info)
    
    logger.info('Ejecutando query de consulta a BD')
    logger.debug(query.get_sql())

    try:
        with DbConnector() as cursor:
            cursor.execute(query.get_sql())
            retval = cursor.fetchone() 
            if retval is not None:
                id_doc = retval[HELP_DOC_KEY_NAME]
                for key in cache.r.scan_iter("help_doc_*"):
                    cache.remove(key)
                return id_doc
            return None 
    except UniqueViolation as e:
        logger.error(f'Error del tipo UniqueViolation: {str(e)}')
        raise Duplicated(e)


def delete_help_doc(id_doc):
    """
    Borra un documento a través de su ID-
    """

    query = Query.from_(docs).delete().where(docs.id == id_doc)
    logger.debug(query.get_sql())

    cache.remove(f'help_doc_{id_doc}')

    try:
        with DbConnector() as cursor:
            cursor.execute(query.get_sql())
            if cursor.rowcount <= 0:
                raise IdNotFound(f'Documento de Ayuda con id {id_doc} no encontrado')
    except IdNotFound:
        logger.exception('Id no encontrado')
        raise IdNotFound('Id no encontrado')


def create_insert(document, sec_info=None):
    
    dt = datetime.now(santiagoTz)
    sec_info = sec_info or {}
    updated_by = document.get('updated_by')
    if updated_by is None:
        rut = sec_info.get('rut')
        updated_by = int(rut) if rut not in (None, '') else None
    
    query = Query.into(docs).columns(
        docs.module,
        docs.section,
        docs.title,
        docs.is_active,
        docs.content,
        docs.last_update,
        docs.updated_by).insert(
            document.get('module') or 'ayuda',
            document.get('section') or '',
            document['title'],
            document.get('is_active', True),
            document['content'],
            dt,
            updated_by
        ).returning('id')
    return query


def create_update(auth_info,document):
    """
    Function to update all fields based on the id and the page number
    """
    dt = datetime.now(santiagoTz)
    update_doc = Query.update(docs)
    logger.info(f"Actualizando documento")

    for key, value in document.items():
        if key not in [HELP_DOC_KEY_NAME]:
            logger.debug(f"{key} -> {value}")
            update_doc = update_doc.set(key,value)

    update_doc.set(docs.modificado_por, auth_info['rut'])
    update_doc.set(docs.fecha_actualizacion, dt)

    update_doc = update_doc.where(docs.id == document[HELP_DOC_KEY_NAME])
    update_doc = update_doc.returning(docs.id)
    logger.debug(f"{update_doc.get_sql()}")
    return update_doc