from backend.shared.db_connector.connector import DbConnector
import logging


class UsuariosRepositorio:

    @staticmethod
    def verificar_usuario(rut_numero):
        with DbConnector() as cursor:
            try:
                query = "select * from cpat.usuarios where rut = %s and estado = true"
                result = cursor.execute(query, (str(rut_numero),)).fetchone()
                if result:
                    return result
                else:
                    return None
            except Exception as e:
                logging.info(e)
                return None
