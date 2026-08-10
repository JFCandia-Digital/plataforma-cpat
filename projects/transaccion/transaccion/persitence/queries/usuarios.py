from pypika import PostgreSQLQuery as Query, CustomFunction
from persitence.queries.tablas import Tablas
import logging

logger = logging.getLogger(__name__)
now = CustomFunction('NOW')

class UsuarioQueries(Tablas):

    def ejemplo(self, rut: int, params: dict) -> str:
        pass