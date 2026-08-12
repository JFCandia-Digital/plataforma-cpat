from endpoints.base_endpoints import BaseEndpoints
from utils.logger import logger_decorator


@logger_decorator
class ProcessEndpoints(BaseEndpoints):
    """
    Clase que se encarga del crud de periodos instituciones
    """