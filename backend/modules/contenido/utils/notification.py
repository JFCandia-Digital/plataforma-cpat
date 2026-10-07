import logging
import os
import psycopg2
import pytz
from datetime import datetime
from pypika import Schema
from pypika import PostgreSQLQuery as Query
from backend.modules.contenido.models.errors import Duplicated, IdNotFound
from psycopg2.errors import UniqueViolation
from backend.shared.db_connector.connector import DbConnector, Cache
from backend.modules.contenido.models.resources import SendNotificationSchema
from backend.modules.contenido.functions.send_notification import simple_notification_connector

logger = logging.getLogger(__name__)
cache = Cache(os.getenv('REDIS_HOST'),os.getenv('REDIS_PORT'),ttl=180,bd=10)
santiagoTz = pytz.timezone(os.getenv('TIME_ZONE',"America/Santiago"))

cpat = Schema('cpat')
notifications_table = cpat.notifications
automatic_notifications_table = cpat.notificaciones_automaticas
recipients_table = cpat.recipients
users_table = cpat.usuarios

NOTI_KEY_NAME = 'id'
ID_NOT_FOUNG_MSG = "Id no encontrado"


def create_notification(notification):
    """
    Crea un registro de notification usando el modelo Masrhmallow: Notification y Recipients
    """
    logger.info('create_notification')
    logger.info(f'Creando notification{notification}')
    dt = datetime.now(santiagoTz)   #Set time stamp
    notification.update({'created_date': dt})
    notification.update({'updated_date': dt})
    logger.info(notification)

    recipients = notification.pop('recipients')

    logger.info('create_notification Antes del insert')

    query = Query.into(notifications_table).columns(
                list(notification.keys())
            ).insert(
                list(notification.values())
            ).returning(NOTI_KEY_NAME)
    
    logger.info('create_notification Despues del insert')
    logger.info(query.get_sql())
    with DbConnector() as cursor:
        try:
            cursor.execute(query.get_sql())
        except psycopg2.errors.UniqueViolation:
            logger.error('Duplicado')
            raise Duplicated('Registro duplicado')
        
        response = cursor.fetchone()
        notification_id = response[NOTI_KEY_NAME]

        logger.info(f'Creado el doc id: {notification_id}')

    if recipients:  # Insertar los recipientes en su tabla correspondiente
        recipient_insert_queries = []
        
        for recipient in recipients:
            recipientInsert = {}
            recipientInsert['notification_id'] = notification_id
            recipientInsert['rut'] = recipient['rut']
            
            recipient_insert_query = Query.into(recipients_table).columns(
                list(recipientInsert.keys())).insert(list(recipientInsert.values()))
            recipient_insert_queries.append(recipient_insert_query)
        
        with DbConnector() as cursor:
            for recipient_insert_query in recipient_insert_queries:
                try:
                    cursor.execute(recipient_insert_query.get_sql())
                except psycopg2.errors.ForeignKeyViolation:
                    logger.error('Fk violation')
                    raise

        correos = [recipient['correo'] for recipient in recipients]
        notificacion_data = {"body": notification['body'], "subject": notification['subject'],
                             "recipients": correos}
        notificacion_schema = SendNotificationSchema()
        envio_correo = False
        try:
            notificacion = notificacion_schema.load(notificacion_data)
            respuesta_envio_correo = simple_notification_connector(notificacion)
            envio_correo = True
        except Exception as e:
            logger.error(f'Error al enviar notificacion: {str(e)}')

        return response[NOTI_KEY_NAME], envio_correo

DEFAULT_UPDATE_FIELDS = "subject,recipients,body,from_id,template_id,send_date,updated_by,updated_date"
NOTIFICATION_UPDATE_FIELDS = os.getenv('NOTIFICATION_UPDATE_FIELDS',DEFAULT_UPDATE_FIELDS).split(',')

RECIPIENT_UPDATE_FIELDS = ["recipient_id", "recipient_type"]

def update_notification(notification):
    """
    Actualiza un registro de documento usando el modelo Masrhmallow: notification
    """
    
    dt = datetime.now(santiagoTz)
    notification.update({'updated_date': dt})
    logger.info(f'Actualizando notification con id {notification[NOTI_KEY_NAME]}')

    recipients = notification.pop('recipients')
    
    query = Query.update(notifications_table)
    # update the fields
    for fname, value in notification.items():
        if fname == NOTI_KEY_NAME:
            query = query.where(notifications_table.id==notification[NOTI_KEY_NAME])
            continue
        elif fname not in NOTIFICATION_UPDATE_FIELDS:
            logger.warn(f'Ignorando campo de update "{fname}" en {__name__}')
            continue
        query = query.set(fname, value)
    
    logger.info(f'Query: {query.get_sql()}')

    logger.info(query.get_sql())
    with DbConnector() as cursor:
        try:
            cursor.execute(query.get_sql())
            affected_rows = cursor.rowcount
            logger.info(f'Filas afectadas: {affected_rows}')
            if affected_rows <= 0:
                raise IdNotFound('El id del notification no fue encontrado')
        
        except psycopg2.errors.UniqueViolation as e:
            """Se arroja si un valor unico """
            logger.exception("Error de valores dunplicados")
            raise Duplicated(e)


    notification_id = notification[NOTI_KEY_NAME]
    logger.info(f'Creado el doc id: {notification_id}')


    for recipient in recipients:
        # where: basado en el identificador de la notificacion en la tabla recipients
        recipient_query = Query.update(recipients_table).where(
            recipients_table.notification_id == notification_id
        )

        for fname, value in recipient.items():
            if fname not in RECIPIENT_UPDATE_FIELDS:
                logger.warn(f'Ignorando campo de update "{fname}" en recipients')
                continue
            recipient_query = recipient_query.set(fname, value)

        logger.info(f'Recipient query: {recipient_query.get_sql()}')

        with DbConnector() as cursor:
            cursor.execute(recipient_query.get_sql())
            affected_rows = cursor.rowcount
            logger.info(f'Filas afectadas en recipients: {affected_rows}')
            if affected_rows <= 0:
                # If the recipient was not found, insert a new record
                recipient_insert_query = Query.into(recipients_table).columns(
                    list(recipient.keys())
                ).insert(
                    list(recipient.values())
                )
                cursor.execute(recipient_insert_query.get_sql())


    return notification[NOTI_KEY_NAME]


def delete_notification(notification_id):
    logger.info("Eliminando Notificacion")

    query = Query.from_(notifications_table) \
        .delete()               \
        .where(notifications_table.id == notification_id).returning('*')
    logger.info(query.get_sql())
    try:
        with DbConnector() as cursor:
            cursor.execute(query.get_sql())
            if cursor.rowcount <= 0:
                raise IdNotFound(f'Notificacion con id {notification_id} no encontrado')
    except IdNotFound:
        logger.exception(ID_NOT_FOUNG_MSG)
        raise IdNotFound(ID_NOT_FOUNG_MSG)


NOTIFICATION_SEARCH_FIELDS = ["id",
                              "subject",
                              "body",
                              "from_id",
                              "template_id",
                              "send_date",
                              "created_date",
                              "is_active",
                              "notification_level",
                              "profiles"]

RECIPIENT_SEARCH_FIELDS = ["recipient_type",
                           "recipient_id",]

def find_notifications(**fields):
    logger.info('Buscando Notificaciones')

    if 'id' in fields:
        logger.info(f'Notification id: {fields["id"]}')
        notification_query = (
            Query.from_(notifications_table)
            .select(*NOTIFICATION_SEARCH_FIELDS)
            .where(notifications_table.id == fields['id'])
        )
    else:
        notification_query = (
            Query.from_(notifications_table)
            .select(*NOTIFICATION_SEARCH_FIELDS)
        )

    # Consulta las notificaciones y busca sus destinatarios
    notifications = []

    # Consulta para obtener los datos de la notificación
    with DbConnector() as cursor:
        cursor.execute(notification_query.get_sql())
        notification_rows = cursor.fetchall()

        for notification_row in notification_rows:
            notification = {
                "id": notification_row['id'],
                "subject": notification_row['subject'],
                "body": notification_row['body'],
                "from_id": notification_row['from_id'],
                "send_date": notification_row['send_date'],
                "recipients": [],
                "is_active": notification_row['is_active'],
                "notification_level": notification_row['notification_level'],
                "profiles": notification_row['profiles'],
            }

            # Consulta para obtener los datos de los destinatarios
            recipient_query = (
                Query.from_(recipients_table)
                .select(users_table.nombres,users_table.correo)
                .join(users_table).on(recipients_table.rut==users_table.rut)
                .where(recipients_table.notification_id == notification_row['id'])
            )

            with DbConnector() as recipient_cursor:
                recipient_cursor.execute(recipient_query.get_sql())
                recipient_rows = recipient_cursor.fetchall()

                for recipient_row in recipient_rows:
                    recipient = {
                        "nombres": recipient_row['nombres'],
                        "correo": recipient_row['correo']
                    }
                    notification["recipients"].append(recipient)

            notifications.append(notification)

    return notifications


# AUTOMATIC NOTIFICATIONS
AUTO_NOTIFICATION_SEARCH_FIELDS = ["id", "subject", "body", "is_active", "profile_destination"]


def create_auto_notification(notification_data: dict):
    """
    Crea un registro de notificación automática.
    """
    logger.info('Creando notificación automática.')
    dt = datetime.now(santiagoTz)   # Set time stamp
    notification_data.update({'created_date': dt})
    notification_data.update({'updated_date': dt})
    logger.debug(notification_data)

    query = Query.into(
        automatic_notifications_table
    ).columns(list(notification_data.keys())).insert(list(notification_data.values())).returning(NOTI_KEY_NAME)
    with DbConnector() as cursor:
        try:
            cursor.execute(query.get_sql())
        except psycopg2.errors.UniqueViolation:
            logger.error('Duplicado')
            raise Duplicated('Registro duplicado')
        else:
            notification = cursor.fetchone()

    return notification


def delete_auto_notification(notification_id):
    logger.info("Eliminando Notificacion")
    query = Query.from_(automatic_notifications_table).delete().where(automatic_notifications_table.id == notification_id)
    try:
        with DbConnector() as cursor:
            cursor.execute(query.get_sql())
            if cursor.rowcount <= 0:
                raise IdNotFound(f'Notificacion con id {notification_id} no encontrado')
    except IdNotFound:
        logger.exception(ID_NOT_FOUNG_MSG)
        raise IdNotFound(ID_NOT_FOUNG_MSG)


def find_auto_notifications(**fields) -> list:
    """
    Look for automatic notifications. The fields returned are defined in
    AUTO_NOTIFICATION_SEARCH_FIELDS. If not searched by id, returns all
    notifications.
    """
    logger.info('Buscando notificaciones automáticas.')

    if 'id' in fields:
        logger.info(f'Buscando notificación con id {fields["id"]}')
        notification_query = Query.from_(
            automatic_notifications_table
        ).select(*AUTO_NOTIFICATION_SEARCH_FIELDS).where(automatic_notifications_table.id == fields['id'])
    else:
        notification_query = Query.from_(automatic_notifications_table).select(*AUTO_NOTIFICATION_SEARCH_FIELDS)

    with DbConnector() as cursor:
        cursor.execute(notification_query.get_sql())
        notifications = cursor.fetchall() or []
        if not notifications:
            logger.error('No se encontraron notificaciones automáticas')
            raise IdNotFound

    return notifications

def upsert_automatic_notifications(notificacion, sec_info, update=False):
    """
    Crea o actualiza una notificacion. El comportamiento depende de la variable "update".
    """

    logger.info("Ingresando a upsert_automatic_notifications()")

    if update:
        logger.info("Actualizando notificacion automatica")

    query = create_update(sec_info, notificacion) if update \
            else create_insert(sec_info, notificacion)

    logger.info('Ejecutando query de consulta a BD')
    logger.debug(query.get_sql())

    try:
        with DbConnector() as cursor:
            cursor.execute(query.get_sql())
            retval = cursor.fetchone() 
            if retval is not None:
                id_doc = retval['id']
                return id_doc
            return None 
    except UniqueViolation as e:
        logger.error(f'Error del tipo UniqueViolation: {str(e)}')
        raise Duplicated(e)


def create_update(auth_info,document):
    """
    Function to update all fields based on the id and the page number
    """
    dt = datetime.now(santiagoTz)
    update_doc = Query.update(automatic_notifications_table)
    logger.info(f"Actualizando documento: {document['id']}")

    for key, value in document.items():
        logger.debug(f"{key} -> {value}")
        update_doc = update_doc.set(key,value)

    update_doc.set(automatic_notifications_table.modificado_por, auth_info['rut'])
    update_doc.set(automatic_notifications_table.fecha_actualizacion, dt)
    update_doc = update_doc.where(automatic_notifications_table.id == document['id'])
    update_doc = update_doc.returning(automatic_notifications_table.id)
    logger.info(f"{update_doc.get_sql()}")
    return update_doc

def create_insert(sec_info,notification):

    dt = datetime.now(santiagoTz)

    query = Query.into(automatic_notifications_table).columns(
        automatic_notifications_table.subject,
        automatic_notifications_table.body,
        automatic_notifications_table.template_id,
        automatic_notifications_table.created_date,
        automatic_notifications_table.send_date,
        automatic_notifications_table.updated_by,
        automatic_notifications_table.updated_date,
        automatic_notifications_table.is_active).insert(
            notification['subject'],
            notification['body'],
            notification['template_id'],
            dt,
            notification['send_date'],
            sec_info['rut'],
            dt,
            notification['is_active']
        ).returning('id')
    return query


def delete_automatic_notification(id_notification:int) -> int:
    '''
    Elimina una notificación
    '''
    logger.info(f'Borrando notificación con id {id_notification}')

    try:
        with DbConnector() as cursor:
            query = Query.from_(automatic_notifications_table) \
                    .delete() \
                    .where(automatic_notifications_table.id == id_notification).returning('id')
            logger.info(f'Ejecutando query de consulta a BD')
            cursor.execute(query.get_sql())
            retval = cursor.fetchone()
            if retval is None:
                raise IdNotFound(f'Notificación con id {id} no encontrado')
    except IdNotFound:
        logger.exception(ID_NOT_FOUNG_MSG)
        raise IdNotFound(ID_NOT_FOUNG_MSG)
