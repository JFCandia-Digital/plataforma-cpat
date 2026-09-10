from cpat_api.modules.administracion.endpoints.base_endpoints import BaseEndpoints
from cpat_api.modules.administracion.utils.logger import logger_decorator
from cpat_api.modules.administracion.excel_manager.excel_manager_users import ExcelManagerUsers


# @logger_decorator
class BulkLoadEndpointsUsers(BaseEndpoints):
    """
    Clase que se encarga del crud de grupos
    """
    # def post(self, body, oae) -> tuple:
    def post(self, body: dict, rut: int, oae: int) -> tuple:
        excel_manager = ExcelManagerUsers(prefix='cargas/usuarios', file_name=body['archivo'])
        response, status_code = excel_manager.excel_processor()
        if status_code == 200:
            response, status_code = self._db_conn(method='POST', df=excel_manager.df, body=body, rut=rut, oae=oae)
        return response, status_code
    

@logger_decorator
class BulkLoadEndpointsPA(BaseEndpoints):
    """
    Clase que se encarga del crud de grupos
    """
    # # def post(self, body, oae) -> tuple:
    # def post(self, body: dict, oae: int) -> tuple:
    #     return self._db_conn(method='POST', body=body, oae=oae)