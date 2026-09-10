from cpat_api.modules.administracion.endpoints.base_endpoints import BaseEndpoints
from cpat_api.modules.administracion.utils.logger import logger_decorator


@logger_decorator
class GroupsEndpoints(BaseEndpoints):
    """
    Clase que se encarga del crud de grupos
    """