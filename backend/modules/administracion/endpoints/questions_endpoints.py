from backend.modules.administracion.endpoints.base_endpoints import BaseEndpoints
from backend.modules.administracion.utils.logger import logger_decorator


@logger_decorator
class QuestionsEndpoints(BaseEndpoints):
    """
    Clase que se encarga del crud de preguntas
    """
