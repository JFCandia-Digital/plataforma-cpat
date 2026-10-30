import logging
import os
import psycopg2
import pytz

from datetime import datetime
from pypika import Schema
from pypika import PostgreSQLQuery as Query
from backend.shared.db_connector.connector import DbConnector

# from utils.db import DbConnector
from .errors import Duplicated, IdNotFound

cpat = Schema("cpat")
notifications_table = cpat.notifications
automatic_notifications_table = cpat.notificaciones_automaticas
recipients_table = cpat.recipients

logger = logging.getLogger(__name__)
AUTO_NOTIFICATION_SEARCH_FIELDS = ["id", "subject", "body", "is_active", "profile_destination"]


def find_auto_notifications(**fields) -> list:

    logger.info("Buscando notificaciones automáticas.")

    if "id" in fields:
        logger.info(f"Buscando notificación con id {fields['id']}")
        notification_query = (
            Query.from_(automatic_notifications_table)
            .select(*AUTO_NOTIFICATION_SEARCH_FIELDS)
            .where(automatic_notifications_table.id == fields["id"])
            .where(automatic_notifications_table.is_active == True)
        )
    else:
        notification_query = Query.from_(automatic_notifications_table).select(*AUTO_NOTIFICATION_SEARCH_FIELDS)

    with DbConnector() as cursor:
        cursor.execute(notification_query.get_sql())
        notifications = cursor.fetchall() or []
        if not notifications:
            logger.error("No se encontraron notificaciones automáticas")
            raise IdNotFound

    return notifications
