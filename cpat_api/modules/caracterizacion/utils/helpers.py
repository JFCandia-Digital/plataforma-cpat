import json
import datetime
import logging
from pypika import Query, Table
from cpat_api.modules.caracterizacion.utils.db import DbConnector

logger = logging.getLogger(__name__)

class DateTimeEncoder(json.JSONEncoder):
    def default(self, o):
        if isinstance(o, datetime.datetime):
            return o.isoformat()
        return json.JSONEncoder.default(self, o)


def is_allowed_by_access(perfil: int, accesos_table: Table, db_connector: DbConnector):
    """
    Busca en la tabla accesos , los accesos que tiene el usuario aplicados
    al modulo de procedimientos administrativos y tramites.
    """
    logger.info('Accediendo a: is_allowed_by_access()')
    # 4= modulo de procedimientos administrativos y tramites
    modulo = 4
    query = (
            Query.from_(accesos_table)
             .select(accesos_table.perfil_id,
                    accesos_table.modulo_id,
                    accesos_table.ver,
                    accesos_table.editar)
            .where(
                (accesos_table.modulo_id == modulo)
                & 
                (accesos_table.perfil_id == perfil)
                )
        )
    
    logger.info(f'Query para is_allowed_by_access: {query.get_sql()}')

    try:
       with db_connector(return_cursor=True) as cursor:
            cursor.execute(query.get_sql())
            result = cursor.fetchone()
            if result is not None:
                logger.info(f"Resultado is_allowed_by_access array: {result}")
                logger.info(f"Resultado is_allowed_by_access: {result[3]}")
                return result[3]
            return False
        
    except Exception as e:
        logger.exception(f'Error al consultar los accesos del perfil {str(e)}')
        return False
