from datetime import datetime, timezone
import pytz
from pypika import Schema
from pypika import PostgreSQLQuery as Query
from pypika import functions as fn
from backend.modules.contenido.models.errors import Duplicated, IdNeeded, IdNotFound, PresignedUrlException
import psycopg2.errors
from backend.shared.db_connector.connector import DbConnector, Cache
import logging, os, re
from backend.modules.contenido.functions.s3_actions import generate_presigned_url
import requests

logger = logging.getLogger(__name__)

cpat = Schema('cpat')
docs = cpat.documentos
cache = Cache(os.getenv('REDIS_HOST'),os.getenv('REDIS_PORT'),ttl=180,bd=10)

timezone = os.getenv('TIME_ZONE',"America/Santiago")
santiagoTz = pytz.timezone(timezone) 

DOC_KEY_NAME = os.getenv('DOC_KEY_NAME','id')
CACHE_DOC_KEY_PREFIX = os.getenv('CACHE_DOC_KEY_PREFIX','documents_')
DATE_TIME_FORMAT = os.getenv('DATE_TIME_FORMAT','%Y-%m-%d %H:%M:%S')

DEFAULT_SEARCH_FILDS = 'id,document_location,doc_title,doc_description,document_type,publication_date,document_size_mb,title,fecha_actualizacion,doc_type,url_resource'
DOC_SEARCH_FIELDS = os.getenv('DOC_SEARCH_FIELDS',DEFAULT_SEARCH_FILDS).split(',')
DEFAULT_UPDATE_FIELDS = "doc_title,document_location,doc_description,document_type,publication_date,document_size_mb,fecha_actualizacion,modificado_por,title,doc_type,url_resource"
DOC_UPDATE_FIELDS = os.getenv('DOC_UPDATE_FIELDS',DEFAULT_UPDATE_FIELDS).split(',')

ID_NOT_FOUNG_MSG = "Id no encontrado"

S3_BUCKET_PREFIX = os.getenv('S3_BUCKET_PREFIX', 'documentos')
S3_BUCKET_NAME = os.getenv('S3_BUCKET_NAME')

# Tipos que acepta Gestión > Contenidos (accept=".pdf,.jpg,.png"). El mimetype lo fija el API, no S3.
TIPOS_ARCHIVO_PERMITIDOS = {
    'pdf': 'application/pdf',
    'png': 'image/png',
    'jpg': 'image/jpeg',
    'jpeg': 'image/jpeg',
}


def tipo_archivo_permitido(document_type) -> bool:
    return str(document_type or '').lower() in TIPOS_ARCHIVO_PERMITIDOS


def ubicacion_documento(doc_id, document_type) -> str:
    """La ubicación la arma siempre el API: el bucket es compartido con respaldos, reportes y transacciones."""
    return f"s3://{S3_BUCKET_NAME}/{S3_BUCKET_PREFIX}/{doc_id}.{document_type}"


def ubicacion_permitida(prefix: str, file_name: str) -> bool:
    """Solo keys directas bajo el prefijo de documentos (sin subcarpetas)."""
    return prefix == S3_BUCKET_PREFIX and bool(file_name) and '/' not in file_name


def cert_s3_parts(document_location: str):
    """Bucket/prefix/key para presign. En cert el Helm fija S3_BUCKET_NAME; la DB puede seguir con URI de prod/devel."""
    raw = (document_location or "").strip()
    path = raw[5:] if raw.lower().startswith("s3://") else raw
    parts = [p for p in path.split("/") if p]
    stored_bucket = parts[0] if parts else ""
    prefix = parts[1] if len(parts) > 2 else (os.getenv("S3_BUCKET_PREFIX") or "documentos")
    file_name = "/".join(parts[2:]) if len(parts) > 2 else (parts[1] if len(parts) > 1 else "")
    env_bucket = (os.getenv("S3_BUCKET_NAME") or "").strip()
    bucket = env_bucket or stored_bucket
    if not prefix:
        prefix = os.getenv("S3_BUCKET_PREFIX") or "documentos"
    return bucket, prefix, file_name


def attach_file_urls(document: dict) -> None:
    """url_preview = same-origin (vue-pdf/axios). url_file = presign regional (descarga <a>, no fetch)."""
    loc = document.get("document_location") or ""
    env_bucket = (os.getenv("S3_BUCKET_NAME") or "").strip()
    try:
        bucket_name, prefix, file_name = cert_s3_parts(loc)
        if env_bucket and file_name:
            document["document_location"] = f"s3://{env_bucket}/{prefix}/{file_name}"
            bucket_name = env_bucket
    except Exception:
        bucket_name, prefix, file_name = "", "", ""
    if file_name and not ubicacion_permitida(prefix, file_name):
        logger.warning(f'document_location fuera de {S3_BUCKET_PREFIX}/, no se firma: {loc}')
        bucket_name, prefix, file_name = "", "", ""
    doc_id = document.get(DOC_KEY_NAME) or document.get("id")
    if doc_id:
        document["url_preview"] = f"/contenidos/archivo/{doc_id}"
    kind = str(document.get("document_type") or "").lower()
    if kind not in ("png", "pdf"):
        return
    if not bucket_name or not file_name:
        logger.warning(f'El "document location" no se pudo dividir: {document.get("document_location")}.')
        return
    try:
        document['url_file'] = generate_presigned_url(
            action='get_object',
            bucket_name=bucket_name,
            prefix=prefix,
            file_name=file_name,
            expires_in=28800 # 8 horas de duracion
        )
    except PresignedUrlException:
        logger.exception('No se encontro el archivo.')


def add_presigned_url_to_image(document:dict) -> None:
    attach_file_urls(document)


def find_documents(**fields):
    logger.info('Buscando documentos')
    logger.debug(f'Fields: {fields}')

    # Caching
    all_documents = []
    for key in cache.r.scan_iter(f"{CACHE_DOC_KEY_PREFIX}*"):
        all_documents.append(cache.get_dict(key))

    if len(all_documents) > 0 and DOC_KEY_NAME not in fields:
        logger.info(f"Cache hit")
        for document in all_documents:
            input_date_str = document['publication_date']
            input_date = datetime.strptime(input_date_str, DATE_TIME_FORMAT)
            document['publication_date'] = input_date.strftime('%a, %d %b %Y %H:%M:%S')

            input_date_str = document['fecha_actualizacion']
            input_date = datetime.strptime(input_date_str, DATE_TIME_FORMAT)
            document['fecha_actualizacion'] = input_date.strftime('%a, %d %b %Y %H:%M:%S')

        env_bucket = (os.getenv("S3_BUCKET_NAME") or "").strip()
        for document in all_documents:
            loc = document.get("url_file") or ""
            needs_presign = document.get("document_type") in ("png", "pdf") and env_bucket and env_bucket not in loc
            if needs_presign or not document.get("url_preview"):
                attach_file_urls(document)
        documentos = sorted(all_documents, key=lambda x: x['publication_date'], reverse=True)
        #return all_documents
        return documentos

    query = Query.from_(docs).select(*DOC_SEARCH_FIELDS)

    if DOC_KEY_NAME in fields:
        query = query.where(docs.id==fields[DOC_KEY_NAME])

    logger.debug(query.get_sql())
    
    with DbConnector() as cursor:
        cursor.execute(query.get_sql())
        response = cursor.fetchall()
        for document in response:   # save to cache
            attach_file_urls(document)
            logger.info(f"DATE TIME DB: {document['publication_date']}")
            cache.set_dict(f"documents_{document[DOC_KEY_NAME]}",document)
        documentos = sorted(response, key=lambda x: x['publication_date'], reverse=True)
        #return response
        return documentos

def update_document(document):
    """
    Actualiza un registro de documento usando el modelo Masrhmallow: Documento
    """
    logger.info('***********************************************************************')
    logger.info('***********************************************************************')
    logger.info('***********************************************************************')
    logger.info('***********************************************************************')
    logger.info('************** Accediendo a la funcion update_document() **************')
    
    if DOC_KEY_NAME not in document:
        raise IdNeeded('No se proporciono el id del documento')

    query_select = Query.from_(docs).select('*').where(docs.id == document[DOC_KEY_NAME])

    with DbConnector() as cursor:

        cursor.execute(query_select.get_sql())
        documento_actual = cursor.fetchone()

        if documento_actual is None:
            raise IdNotFound(ID_NOT_FOUNG_MSG)

        fecha_actualizacion = datetime.now(santiagoTz)
        fecha_actualizacion = fecha_actualizacion.strftime(DATE_TIME_FORMAT)
        nuevo_nombre = document['doc_title']
        nuevo_nombre = nuevo_nombre.replace('.', '-')
        nuevo_nombre = re.sub(r'[^\w\s-]', '', nuevo_nombre)
        nuevo_nombre = re.sub(r'\s+', '-', nuevo_nombre)

        document.update({'fecha_actualizacion': fecha_actualizacion})
        document.update({'doc_title': nuevo_nombre.lower()})

        # document_location del cliente se descarta: es la misma key que firma upload_file_url
        document.pop("document_location", None)
        if document.get("doc_type") == 1 and document.get("document_type"):
            document["document_location"] = ubicacion_documento(document[DOC_KEY_NAME], document["document_type"])

        if documento_actual['doc_type'] == 1:
            logger.info('documento_actual[doc_type] == 1')
            if document['doc_type'] == 1:
                logger.info('document[doc_type] == 1')
                if documento_actual['doc_title'] != document['doc_title']:
                    logger.info('documento_actual[doc_title] != document[doc_title]')
                    documento_id = documento_actual['id']
                    tipo_documento = documento_actual['document_type']

                    if document["subida_archivo"]:
                        flag_eliminacion = eliminar_archivo_documento(documento_id, tipo_documento)
                        logger.info(f"Eliminacion de archivo: {flag_eliminacion}")
                    else:
                        del document["doc_title"]
                        del document["doc_type"]
                        del document["document_size_mb"]
                        del document["document_type"]
                        document.pop("document_location", None)
                        del document["url_resource"]
            else:
                logger.info('ELSE')
                documento_id = documento_actual['id']
                tipo_documento = documento_actual['document_type']
                flag_eliminacion = eliminar_archivo_documento(documento_id, tipo_documento)
                logger.info(f"Eliminacion de archivo: {flag_eliminacion}")

        query = Query.update(docs).where(docs.id == document[DOC_KEY_NAME]).returning(DOC_KEY_NAME)

        for fname, value in document.items():
            if fname not in DOC_UPDATE_FIELDS:
                logger.info(f'Ignorando campo de update "{fname}" en {__name__}')
                continue
            query = query.set(fname, value)

        logger.debug(f'Query: {query.get_sql()}')

        try:
            cursor.execute(query.get_sql())
            affected_rows = cursor.rowcount
            logger.info(f'Filas afectadas: {affected_rows}')
            if affected_rows <= 0:
                raise IdNotFound(ID_NOT_FOUNG_MSG)
            for key in cache.r.scan_iter(f"{CACHE_DOC_KEY_PREFIX}*"):
                cache.remove(key)
            return document[DOC_KEY_NAME]
        except psycopg2.errors.UniqueViolation as e:
            """Se arroja si un valor unico """
            logger.exception("Error de valores dunplicados")
            raise Duplicated(e)


def create_document(document):
    """
    Crea un registro de documento usando el modelo Masrhmallow: Documento
    """
    logger.info('Creando documento')
    dt = datetime.now(santiagoTz)
    dt = dt.strftime(DATE_TIME_FORMAT)
    document.update({'fecha_creacion': dt})
    document.update({'fecha_actualizacion': dt})

    document.pop('document_location', None)
    if document['doc_type'] == 1:
        document.update({'document_location': ubicacion_documento(document[DOC_KEY_NAME], document['document_type'])})
        nuevo_nombre = document['doc_title']
        nuevo_nombre = nuevo_nombre.replace('.', '-')
        nuevo_nombre = re.sub(r'[^\w\s-]', '', nuevo_nombre)
        nuevo_nombre = re.sub(r'\s+', '-', nuevo_nombre)
        document.update({'doc_title': nuevo_nombre.lower()})

    logger.debug(document)
    query = Query.into(docs).columns(list(document.keys())).insert(list(document.values())).returning(DOC_KEY_NAME)
    logger.debug(query.get_sql())

    with DbConnector() as cursor:
        try:
            cursor.execute(query.get_sql())
        except psycopg2.errors.UniqueViolation:
            logger.error('Duplicado')
            raise Duplicated('Registro duplicado')
        response = cursor.fetchone()
        id_doc = response[DOC_KEY_NAME]
        
        for key in cache.r.scan_iter(f"{CACHE_DOC_KEY_PREFIX}*"):
            if key is not None:
                cache.remove(key)
        logger.info(f'Creado el doc id: { id_doc }')
        return response[DOC_KEY_NAME]


def delete_document(id):
    '''
    Elimina un registro de documento
    '''
    logger.info("Ingresando a la funcion delete_document()")
    
    try:
        query_select = Query.from_(docs).select(docs.doc_type, docs.document_type).where(docs.id == id)
        query = Query.from_(docs) \
            .delete()               \
            .where(docs.id == id).returning(DOC_KEY_NAME)
        logger.debug(query.get_sql())

        with DbConnector() as cursor:
            cursor.execute(query_select.get_sql())
            data_documento = cursor.fetchone()
            cursor.execute(query.get_sql())
            retval = cursor.fetchone()
            if retval is None:
                raise IdNotFound(f'Documento con id {id} no encontrada')
            cache.remove(f'documents_{id}')
            if data_documento['doc_type'] == 1:
                flag_eliminacion = eliminar_archivo_documento(id, data_documento['document_type'])
                logger.info(f"Eliminacion de archivo: {flag_eliminacion}")
    except IdNotFound:
        logger.exception(ID_NOT_FOUNG_MSG)
        raise IdNotFound(ID_NOT_FOUNG_MSG)


def eliminar_archivo_documento(documento_id, tipo_documento):

    try:
        logger.info("###################################################")
        logger.info("##################### eliminar_archivo_documento ##############################")

        flag = False
        url_eliminacion = None
        key = documento_id + "." + tipo_documento
        url_eliminacion = generate_presigned_url(action='delete_object',
                                                 bucket_name=os.getenv('S3_BUCKET_NAME'),
                                                 prefix=os.getenv('S3_BUCKET_PREFIX'),
                                                 file_name=key)
        
        logger.info(f"ELIMINAR: {url_eliminacion}")
        
        if url_eliminacion is None:
            logger.info("No se pudo obtener la url prefirmada para eliminar el archivo.")
            return flag

        logger.info(f"URL de eliminación {url_eliminacion}")

        response = requests.delete(url_eliminacion)

        logger.info(f"RESPONSE de eliminación {response}")

        if response.status_code == 204:
            logger.info("El archivo ha sido eliminado correctamente. 204")
            flag = True
        else:
            logger.info(f"Error al eliminar el archivo 1: {response.status_code} - {response.text}")
    except Exception as e:
        logger.exception(f"Error al eliminar el archivo 2 - {e}")

    logger.info("###################################################")
    logger.info("###################################################")

    return flag