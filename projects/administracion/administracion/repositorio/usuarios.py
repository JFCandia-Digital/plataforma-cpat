from config import db
#from pypika import PostgreSQLQuery, Table
from sqlalchemy import text
import logging
from pypika import PostgreSQLQuery as Query, Table, Order, CustomFunction, functions as fn
from pypika.functions import Cast
from utils.queries.usuarios import UsuarioQueries


logger = logging.getLogger(__name__)
now = CustomFunction('NOW')
tbl_usuarios = Table("cpat.usuarios")

class UsuariosRepositorio:


    @staticmethod
    def obtener_usuario_por_rut(rut_numero):
        try:
            query = "select * from cpat.usuarios where rut = :rut_numero"
            #query = PostgreSQLQuery.from_(user_table).select('*').where(user_table.rut==rut_numero).get_sql()
            result = db.session.execute(text(query), {"rut_numero": rut_numero}).fetchone()
            if result:
                return dict(result._mapping)
            else:
                return None
        except Exception as e:
            logging.info(e)
            return None

    @staticmethod
    def obtener_usuarios_permisos(rut, params) -> tuple:
        """
        Metodo para obtener el listado de usuarios en la BD
        """
        status_code = 200
        usuario_query = UsuarioQueries()
        query = usuario_query.obtener_query_usuarios_permisos(rut, params)
        resultado = db.session.execute(text(query))
        result = resultado.fetchall()
        """
        if kwargs.get('rut') and not result:
            return ResponseFactory.user_not_exists(rut=kwargs.get('rut'))

        logging.info(f"result {result}")
        logging.info(f"status_code {status_code}")
        """

        return [row._asdict() for row in result], status_code


