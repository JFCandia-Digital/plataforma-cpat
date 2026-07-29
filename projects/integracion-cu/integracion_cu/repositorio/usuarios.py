from config import db
from pypika import PostgreSQLQuery, Table
from sqlalchemy import text

user_table = Table("cpat.usuarios")

class UsuariosRepositorio:

    @staticmethod
    def verificar_usuario(rut_numero):
        try:
            query = "select * from cpat.usuarios where rut = :rut_numero"
            #query = PostgreSQLQuery.from_(user_table).select('*').where(user_table.rut==rut_numero).get_sql()
            result = db.session.execute(text(query), {"rut_numero": rut_numero}).fetchone()
            if result:
                return dict(result._mapping)
            else:
                return {}
        except Exception as e:
            print(e)
            return dict({})