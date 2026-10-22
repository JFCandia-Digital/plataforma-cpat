from backend.shared.db_connector.connector import DbConnector
from backend.modules.administracion.utils.logger import logger_decorator


class BaseEndpoints():
    def __init__(self, DBManager) -> None:
        self.db_manager = DBManager()
        self.db_mapping = {
            'GET': self.db_manager.get,
            'DELETE': self.db_manager.delete,
            'POST': self.db_manager.post,
            'PATCH': self.db_manager.patch,
            'PUT': self.db_manager.put
        }

    @logger_decorator
    def _db_conn(self, method: str, **kwargs) -> tuple:
        """
        Metodo para ejecutar queries en la base de datos
        """
        with DbConnector() as cursor:
            response, status_code = self.db_mapping[method](cursor, **kwargs)
        return response, status_code
    
    @logger_decorator
    def get(self, **kwargs):
        """
        Metodo para obtener un objeto de la base de datos
        """
        return self._db_conn(method='GET', **kwargs)

    def delete(self, **kwargs) -> tuple:
        """
        Metodo para eliminar un objeto de la base de datos
        """
        return self._db_conn(method='DELETE', **kwargs)
    
    def post(self, **kwargs) -> tuple:
        """
        Metodo para crear un objeto en la base de datos
        """
        return self._db_conn(method='POST', **kwargs)
    
    def patch(self, **kwargs) -> tuple:
        """
        Metodo para modificar un objeto en la base de datos
        """
        return self._db_conn(method='PATCH', **kwargs)
    
    def put(self, **kwargs) -> tuple:
        """
        Metodo para modificar un objeto en la base de datos
        """
        return self._db_conn(method='PUT', **kwargs)