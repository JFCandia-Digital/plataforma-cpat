from endpoints.base_endpoints import BaseEndpoints
from utils.logger import logger_decorator


@logger_decorator
class GroupsEndpoints(BaseEndpoints):
    """
    Clase que se encarga del crud de grupos
    """