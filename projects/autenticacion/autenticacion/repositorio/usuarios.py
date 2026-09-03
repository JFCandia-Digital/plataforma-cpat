from db_connector.connector import DbConnector
#from config import db
from pypika import PostgreSQLQuery, Table
from sqlalchemy import text
import logging

user_table = Table("cpat.usuarios")

class UsuariosRepositorio:

    @staticmethod
    def verificar_usuario(rut_numero):
        with DbConnector() as cursor:
            try:
                #query = "select * from cpat.usuarios where rut = :rut_numero"
                #query = PostgreSQLQuery.from_(user_table).select('*').where(user_table.rut==rut_numero).get_sql()
                query = "select * from cpat.usuarios where rut = %s"
                result = cursor.execute(query, (str(rut_numero),)).fetchone()
                #result = db.session.execute(text(query), {"rut_numero": rut_numero}).fetchone()
                if result:
                    logging.info(result)
                    return result
                    #return dict(result._mapping)
                else:
                    return None
            except Exception as e:
                logging.info(e)
                return None