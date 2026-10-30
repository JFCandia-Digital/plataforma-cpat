import logging
import os
import json
from sqlalchemy import or_
from typing import Dict, List
from webargs.flaskparser import use_args
from backend.modules.reporte.models import Indicator, Report, ReportProfile
from backend.modules.reporte.schemas.report_schema import ReportDetailSchema, ReportDocumentSchema
from backend.modules.reporte.schemas.extra import ReportAPIQueryParameters, UserScopeHeaders
from backend.modules.reporte.utils.helpers import period_transactions_enabled
from backend.modules.reporte.utils.queries import (
    get_available_periods_brecha,
    is_dti_institution,
    get_institutions_by_profile,
    get_status_institution,
    get_available_month,
    get_available_years,
    get_available_historic_dates,
)
from backend.shared.db_connector.connector import DbConnector, Cache
from flask.views import MethodView
from backend.modules.reporte.config import db
from flask import request
from backend.shared.check_permission import check_permission
from backend.shared.constantes import PermissionEnum, ModuleEnum

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

redis_cache = Cache(os.getenv("REDIS_HOST"), os.getenv("REDIS_PORT"))


def _process_indicators(indicators: List[Indicator], oae_collection: List[int]) -> List[Dict]:
    processed_indicators = []
    for indicator in indicators:
        try:
            retval = indicator.get_query_result(oae=oae_collection)
            processed_indicators.append(
                {
                    "name": indicator.name,
                    "is_visible": indicator.is_visible,
                    "kind": indicator.kind,
                    "value": retval["value"],
                    "percent": None if "percent" not in retval else retval["percent"],
                }
            )
        except Exception:
            logger.error(f"Error en indicador: {indicator.name}")
            logger.exception(f"Al ejecutrar query, con collecion: {oae_collection}")
            continue

    return processed_indicators


def _handle_cache(query_params, cache_key):
    needs_cache = query_params.get("cache", True)
    if needs_cache:
        data = redis_cache.get_dict(cache_key)
        if data:
            # logger.info('hit')
            return data
        # logger.info('Miss')
    else:
        # logger.info('Removiendo cache')
        redis_cache.remove(cache_key)


class ReportDetail(MethodView):
    """
    Retrieve the detail of a specific report.
    """

    schema_class = ReportDetailSchema

    @check_permission(PermissionEnum.READ_ALL, ModuleEnum.REPORTS)
    @use_args(UserScopeHeaders(), location="headers")
    def get(self, headers: dict, report_id: int):
        # logger.info(f'Getting report with id: {report_id}')
        report = db.get_or_404(Report, report_id)
        oae_collection = get_institutions_by_profile(rut=headers["rut"], oae=headers["oae"], profile=headers["perfil"])
        detailed_report = {
            "id": report.id,
            "name": report.name,
            "view": report.view,
            "indicators": _process_indicators(indicators=report.indicators, oae_collection=oae_collection),
        }
        return self.schema_class().dump(detailed_report), 200


class ReportList(MethodView):
    """
    Retrieve a list of all available reports. Optionally, filter by
    downloadable or indicator collection.
    """

    schema_class = ReportDetailSchema

    def _set_document_filters(self, documents: List[Dict]):
        """
        Set the filters for the document reports. This is a workaround
        to avoid having to create a new model for the document reports.

        :param documents: List of document reports.
        :return: List of document reports with filters.
        """
        try:
            for document in filter(lambda item: isinstance(item.filters, dict), documents):
                if "Año" in document.filters:
                    document.filters["Año"]["options"] = get_available_years(report_name=document.name)

                if "Mes" in document.filters:
                    document.filters["Mes"]["options"] = get_available_month()

                if "Periodo" in document.filters:
                    document.filters["Periodo"]["options"] = get_available_periods_brecha()

                if "Fecha" in document.filters:
                    document.filters["Fecha"]["options"] = get_available_historic_dates()

                setattr(
                    document,
                    "required",
                    [
                        filter_name
                        for filter_name, filter_data in document.filters.items()
                        if filter_data.get("required")
                    ],
                )

            return documents
        except Exception as e:
            logger.error(e)

    @check_permission(PermissionEnum.READ_ALL, (ModuleEnum.REPORTS, ModuleEnum.HOME))
    @use_args(ReportAPIQueryParameters(), location="query")
    def get(self, query_params: dict):
        oae = request.headers.get("oae")
        rut = request.headers.get("rut")
        profile = request.headers.get("perfil")
        document = "doc" if "is_document" in query_params else "items"
        cache_key = f"{oae}-{rut}-{profile}-{document}"
        filter_oae = oae
        isResume = False
        data_cache = _handle_cache(query_params, cache_key)
        if data_cache:
            return data_cache

        if "oaeId" in query_params and profile == 1:
            # logger.info('Entre a condición')
            filter_oae = query_params["oaeId"]

        if "isAdmin" in query_params and profile == 1:
            isResume = query_params["isAdmin"]

        # Query parameters
        is_document = query_params.get("is_document", False)

        # logger.info(f"RUT={rut} : OAE={oae} : Perfil={profile} : Filtro={filter_oae}")
        oae_collection = get_institutions_by_profile(rut=rut, oae=filter_oae, profile=profile)

        reports_stmt = (
            db.select(Report)
            .join(ReportProfile, Report.id == ReportProfile.id_report)
            .where(Report.is_document.is_(is_document))
            .order_by(Report.order)
        )
        # reports_stmt = db.select(Report).where(Report.is_document.is_(is_document)).order_by(Report.order)

        if isResume:
            indicator_instance = Indicator()
            resume = indicator_instance.get_query_resume()
            return resume

        # Workaround to hide DTI related reports
        logger.info(f"is_dti_institution: {is_dti_institution(oae=filter_oae)}")
        if not is_dti_institution(oae=filter_oae) and profile != 1:
            reports_stmt = reports_stmt.where(Report.acronym.notilike("%CB%"))

        # Workaround to hide transactions related reports
        hide_transactions = not period_transactions_enabled(oae_id=filter_oae)

        if hide_transactions:
            reports_stmt = reports_stmt.where(Report.name.notilike("%transacciones%"))

        if is_document:
            # reports_stmt = reports_stmt.where(Report.only_admin.is_(profile == 1 or profile == 6))
            reports_stmt = reports_stmt.where(ReportProfile.id_profile == profile, ReportProfile.active == True)

            logger.info(f"reports_stmt--> {reports_stmt}")

            # logger.info(f'reports_stmt is document--> {reports_stmt}' )
            self.schema_class = ReportDocumentSchema
            reports = db.session.scalars(reports_stmt).all()
            # logger.info(f"reports in 'is_document' --> {reports}") # example: [<Report 6>, <Report 7>, <Report 8>, <Report 14>]
            # Add filters to document reports
            filtered_reports = self._set_document_filters(reports)
            # logger.info(f"fitered_reports --> {filtered_reports}" ) # example: [<Report 6>, <Report 7>, <Report 8>, <Report 14>]
            # Create a schema instance with the filters
            schema = self.schema_class()

            dumped_reports = dump_reports(filtered_reports, schema)
            # logger.info(f"dumped_reports --> {dumped_reports}" )
            query = "SELECT id, tipo from cpat.instituciones where id = %s"
            dbc = DbConnector()
            with dbc as con:
                with con.cursor() as cur:
                    cur.execute(query, (oae,))
                    tipo = cur.fetchone()

            return {
                "items": dumped_reports,
                "institutional_status": get_status_institution(oae, profile),
                "institucion": tipo,
            }, 200

            # return {'items': dumped_reports }, 200

        reports_stmt = reports_stmt.where(Report.indicators.any())

        # logger.info(f'reports_stmt final --> {reports_stmt}' )
        reports = []
        for report in db.session.scalars(reports_stmt).all():
            reports.append(
                {
                    "id": report.id,
                    "name": report.name,
                    "view": report.view,
                    "indicators": _process_indicators(indicators=report.indicators, oae_collection=oae_collection),
                }
            )

        retval = {"items": self.schema_class(many=True).dump(reports)}

        redis_cache.set_dict(cache_key, retval)

        return {"items": self.schema_class(many=True).dump(reports)}, 200


def dump_reports(filtered_reports, schema) -> List[Dict]:
    dumped_reports = []
    for report in filtered_reports:
        # logger.info(f"report --> {report}" )
        # logger.info(f"report fields --> {report.__dict__}" )
        # Parse the JSON data in the 'filters' field if it exists
        if report.filters is not None:
            # Check if report.filters is a dictionary before using json.loads
            if isinstance(report.filters, dict):
                logger.info("Skipping json.loads as 'report.filters' is already a dictionary.")
            else:
                report.filters = json.loads(report.filters)
        dumped_report = schema.dump(report)
        # logger.info(f"dumped_report --> {dumped_report}" )
        dumped_reports.append(dumped_report)
    return dumped_reports
