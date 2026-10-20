import logging
import os
import json
from sqlalchemy import or_
from typing import Dict, List
from webargs.flaskparser import use_args
from backend.modules.reporte.models import Indicator, Report
from backend.modules.reporte.schemas.report_schema import ReportDetailSchema, ReportDocumentSchema
from backend.modules.reporte.schemas.extra import ReportAPIQueryParameters, UserScopeHeaders
from backend.modules.reporte.utils.helpers import period_transactions_enabled
from backend.modules.reporte.utils.queries import get_estadisticas, get_statictis_general
from flask.views import MethodView
from backend.shared.db_connector.connector import Cache
from backend.shared.check_permission import check_permission
from backend.shared.constantes import PermissionEnum, ModuleEnum

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

#Coneccion con cache
logger.info(f'Conectando con redis: {os.getenv("REDIS_HOST","cpat-redis")}:{os.getenv("REDIS_PORT",6379)}')
redis_cache = Cache(os.getenv('REDIS_HOST'),os.getenv('REDIS_PORT'))


class StatisticDetail(MethodView):
    """
    statistics by institution
    """
    #schema_class = ReportDetailSchema

    @check_permission(PermissionEnum.READ_ALL, (ModuleEnum.HOME, ModuleEnum.STATISTICS))
    @use_args(UserScopeHeaders(), location='headers')
    def get(self, headers: dict, statistic_id=None):
        
        # logger.info(f'Getting statistic with id: {statistic_id}')
        statistics_collection = get_estadisticas(statistic_id)
        return statistics_collection


class StatisticGeneral(MethodView):
    """
    statistics general by institution
    """

    @check_permission(PermissionEnum.READ_ALL, ModuleEnum.STATISTICS)
    @use_args(UserScopeHeaders(), location='headers')
    def get(self, headers: dict, oae_id=None):
        try:
            result, status = get_statictis_general(oae_id)
            return result, status
        except Exception as e:
            logger.error(f'error: {e}')
            return {"message": str(e)}, 500
