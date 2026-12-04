import logging
import os
import json
from sqlalchemy import or_
from typing import Dict, List
from webargs.flaskparser import use_args
from backend.modules.reporte.models import Report
from backend.modules.reporte.schemas.report_schema import ReportDocumentSchema
from backend.modules.reporte.schemas.extra import ReportAPIQueryParameters, UserScopeHeaders
from backend.modules.reporte.utils.queries import get_estadisticas, get_statictis_general
from flask.views import MethodView
from backend.shared.db_connector.connector import Cache
from backend.shared.check_permission import check_permission
from backend.shared.constantes import PermissionEnum, ModuleEnum

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Coneccion con cache
logger.info(f"Conectando con redis: {os.getenv('REDIS_HOST', 'cpat-redis')}:{os.getenv('REDIS_PORT', 6379)}")
redis_cache = Cache(os.getenv("REDIS_HOST"), os.getenv("REDIS_PORT"))

PERFILES_TODAS_LAS_INSTITUCIONES = (1, 6)  # Administrador e Invitado General


class StatisticDetail(MethodView):
    """
    statistics by institution
    """

    @check_permission(PermissionEnum.READ_ALL, (ModuleEnum.HOME, ModuleEnum.STATISTICS))
    @use_args(UserScopeHeaders(), location="headers")
    def get(self, headers: dict, statistic_id=None):
        try:
            perfil_id = int(headers.get("perfil"))
            header_oae_id = int(headers.get("oae"))

            # Sin institución (filtro vacío en el inicio): totales de todas las instituciones,
            # solo para quienes pueden ver cualquier institución.
            if statistic_id is None:
                if perfil_id not in PERFILES_TODAS_LAS_INSTITUCIONES:
                    return {
                        "message": "No tiene permisos para acceder a las estadísticas de todas las instituciones."
                    }, 403
                return get_estadisticas(None)

            target_oae_id = int(statistic_id)

            if not _is_oae_authorized(perfil_id, header_oae_id, target_oae_id):
                return {"message": "No tiene permisos para acceder a las estadísticas de esta institución."}, 403

            statistics_collection = get_estadisticas(target_oae_id)
            return statistics_collection
        except (TypeError, ValueError):
            return {"message": "Identificador de institución inválido."}, 400
        except Exception as e:
            logger.exception("Error al obtener las estadísticas de la institución")
            return {"message": str(e)}, 500


class StatisticGeneral(MethodView):
    """
    statistics general by institution
    """

    @check_permission(PermissionEnum.READ_ALL, ModuleEnum.STATISTICS)
    @use_args(UserScopeHeaders(), location="headers")
    def get(self, headers: dict, oae_id=None):
        try:
            perfil_id = int(headers.get("perfil"))
            header_oae_id = int(headers.get("oae"))
            target_oae_id = int(oae_id)

            if not _is_oae_authorized(perfil_id, header_oae_id, target_oae_id):
                return {"message": "No tiene permisos para acceder a las estadísticas de esta institución."}, 403

            result, status = get_statictis_general(target_oae_id)
            return result, status
        except Exception as e:
            logger.error(f"error: {e}")
            return {"message": str(e)}, 500


def _is_oae_authorized(perfil_id: int, header_oae_id: int, target_oae_id: int) -> bool:
    """Valida si el perfil autenticado tiene alcance sobre target_oae_id."""
    if perfil_id in PERFILES_TODAS_LAS_INSTITUCIONES:
        return True
    if target_oae_id == header_oae_id:
        return True
    # Invitado Ministerial: su ministerio (arriba) y las instituciones hijas, vigentes o no, igual que
    # puede_ver_pa (caracterización), check_query_oae (transacciones) y oae_permitida (eliminar.py)
    if perfil_id == 7:
        from backend.shared.db_connector.connector import DbConnector

        with DbConnector(return_cursor=True) as cursor:
            cursor.execute(
                """
                SELECT 1
                FROM cpat.instituciones
                WHERE id = %s AND padre = %s
                LIMIT 1
                """,
                (target_oae_id, header_oae_id),
            )
            return cursor.fetchone() is not None
    return False
