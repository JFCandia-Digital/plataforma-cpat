import logging
from flask import current_app, request
from webargs.flaskparser import use_args
from backend.modules.reporte.config.common import BaseConfig
from backend.modules.reporte.config.extensions import queue
from backend.modules.reporte.models import Report, ReportProfile
from backend.modules.reporte.service import REPORT_FILE_FORMATS
from backend.modules.reporte.service.data_providers import (
    CAPFDataProviderCustom,
    PSDataProviderCustom,
    CDUDataProviderCustom,
    PERFIL,
    CTDataProviderCustom,
    CBDataProviderCustom,
    HAPFDataProviderCustom,
    CNADDataProviderCustom,
    CMNADataProviderCustom,
    CDRADataProviderCustom,
    CPADDataProviderCustom,
    INSTDataProviderCustom,
)
from backend.modules.reporte.service.generators import XLSXCustom, CSVCustom, ZIPCustom, PDFCustom
from backend.modules.reporte.schemas.extra import ReportFileAPIQueryParameters, UserScopeHeaders
from backend.modules.reporte.schemas.report_schema import ReportFileSchema
from backend.modules.reporte.utils.s3 import generate_presigned_url, upload_file
from backend.modules.reporte.utils.helpers import (
    build_report_filepath,
    clean_temporary,
    get_current_year,
    ruta_archivo_brechas,
)
from backend.modules.reporte.utils.queries import get_instituciones_por_id, get_mes_anio_brecha_instituciones
from backend.modules.reporte.service.ct_export import is_central_filter, is_municipality_filter, report_job_timeout
from flask.views import MethodView
from backend.modules.reporte.config import db
from backend.shared.check_permission import check_permission
from backend.shared.constantes import PermissionEnum, ModuleEnum

logger = logging.getLogger(__name__)

_FILTRO_NO_VALIDO_PERFIL = "Filtro no valido para el perfil actual"


class ReportFileContentCustom(MethodView):
    available_formats = REPORT_FILE_FORMATS
    GLOBAL_REPORT_ACRONYMS = {"CNAD", "CMNA", "CDRA", "CPAD", "HAPF", "INST"}
    GLOBAL_PROFILES = {1, 6}  # Administrador (1) e Invitado General (6)

    data_provider_classes = {
        "CAPF": CAPFDataProviderCustom,
        "PS": PSDataProviderCustom,
        "CDU": CDUDataProviderCustom,
        "CT": CTDataProviderCustom,
        "CB": CBDataProviderCustom,
        "CBZ": CBDataProviderCustom,
        "CAPFZ": CAPFDataProviderCustom,
        "HAPF": HAPFDataProviderCustom,
        "CNAD": CNADDataProviderCustom,
        "CMNA": CMNADataProviderCustom,
        "CDRA": CDRADataProviderCustom,
        "CPAD": CPADDataProviderCustom,
        "INST": INSTDataProviderCustom,
    }
    generator_classes = {"CSV": CSVCustom, "XLSX": XLSXCustom, "ZIP": ZIPCustom, "PDF": PDFCustom}
    schema_class = ReportFileSchema

    @check_permission(PermissionEnum.READ_ALL, ModuleEnum.REPORTS)
    @use_args(ReportFileAPIQueryParameters(), location="query")
    def get(self, query_params: dict, report_id: int):
        report = db.get_or_404(Report, report_id)
        oae = request.headers.get("oae")
        profile = request.headers.get("perfil")
        profile_id = int(profile)

        has_profile_access = db.session.scalar(
            db.select(ReportProfile.id).where(
                ReportProfile.id_report == report.id,
                ReportProfile.id_profile == profile_id,
                ReportProfile.active.is_(True),
            )
        )
        if not has_profile_access:
            return {"error": "No tienes permisos para generar este reporte."}, 403

        # solo_admin agrupa los reportes de alcance global: Administrador e Invitado General (ver report_api.py)
        if getattr(report, "only_admin", False) and profile_id not in self.GLOBAL_PROFILES:
            return {"error": "Este reporte está restringido a administradores e invitados generales."}, 403

        if (report.acronym or "").upper() in self.GLOBAL_REPORT_ACRONYMS and profile_id not in self.GLOBAL_PROFILES:
            return {"error": "No tienes permisos para generar reportes consolidados de todas las instituciones."}, 403

        file_format = str(query_params.get("_format", "csv")).upper()
        filter_by = query_params.get("filters", "")
        year = query_params.get("year", get_current_year())
        period = query_params.get("period", None)
        month = query_params.get("month", None)

        data_provider_filters = {
            "year": year,
            "institutions": filter_by or "",
            "id": oae,
            "perfil": profile,
            "oae": oae,
            "period": period,
            "month": month,
        }
        j_timeout = report_job_timeout(report.acronym, report.id)
        job = queue.enqueue(
            self.generate_report_job,
            report.id,
            file_format,
            data_provider_filters,
            job_timeout=j_timeout,
            result_ttl=86400,
            failure_ttl=86400,
        )
        return {"job_id": job.id}, 202

    def generate_report_job(self, report_id: int, file_format: str, data_provider_filters: dict):

        with current_app.app_context():
            report = db.get_or_404(Report, report_id)
            reporte_acronimo = report.acronym.lower()
            supported_formats = report.supported_formats or []
            try:
                perfil = int(data_provider_filters.get("perfil") or 0)
            except (TypeError, ValueError):
                perfil = 0
            institucion = str(data_provider_filters.get("institutions") or "").lower()

            if report.acronym.lower() == "cb":
                data_institucion = get_instituciones_por_id(data_provider_filters.get("id", None))
                cod_seguimiento = (data_institucion["CODIGO"] or f"XX-XXX-XXXXX").replace("-", "")
                fecha = get_mes_anio_brecha_instituciones(data_provider_filters["period"], data_provider_filters["oae"])
                temporary_path = ruta_archivo_brechas(codigo_seguimiento=cod_seguimiento, fecha=fecha, fmt="pdf")
            else:
                temporary_path = build_report_filepath(
                    filename=report.name, fmt=self.available_formats.get(file_format, "")
                )
            data_provider_class = self.data_provider_classes.get(report.acronym)

            if data_provider_class is None:
                raise RuntimeError(f"No se encontró un proveedor de datos para el reporte {report.acronym}.")

            if (
                perfil in [PERFIL.ADMINISTRADOR.value, PERFIL.COORDINADOR.value]
                and reporte_acronimo == "capf"
                and not (is_municipality_filter(institucion) or is_central_filter(institucion))
            ):
                raise RuntimeError(_FILTRO_NO_VALIDO_PERFIL)

            if reporte_acronimo == "cdu" and perfil != PERFIL.ADMINISTRADOR.value:
                raise RuntimeError(_FILTRO_NO_VALIDO_PERFIL)

            # Estado de avance: Administrador e Invitado General (migración 0180)
            if reporte_acronimo == "ps" and perfil not in self.GLOBAL_PROFILES:
                raise RuntimeError(_FILTRO_NO_VALIDO_PERFIL)

            if (
                reporte_acronimo in ["cnad", "cmna", "cdra", "cpad", "hapf", "inst"]
                and perfil not in self.GLOBAL_PROFILES
            ):
                raise RuntimeError(_FILTRO_NO_VALIDO_PERFIL)

            generator_class = self.generator_classes.get(file_format)
            if generator_class is None or file_format.lower() not in supported_formats:
                raise RuntimeError(f"Formato {file_format} no soportado.")

            data_provider = data_provider_class(filters=data_provider_filters)
            try:
                generator_class().generate_report(output_file=temporary_path, data_provider=data_provider)
            except Exception:
                logger.exception(
                    "Error al generar el reporte %s con formato %s.",
                    report.name,
                    file_format,
                )
                raise
            logging.info(f"path {temporary_path}")
            try:
                upload_file(
                    bucket_name=BaseConfig.S3_REPORTS_BUCKET,
                    filepath=f"{BaseConfig.TMP_DIR}/{temporary_path}",
                    s3_key=temporary_path,
                )
                presigned_url = generate_presigned_url(
                    client_method="get_object",
                    method_parameters={"Bucket": BaseConfig.S3_REPORTS_BUCKET, "Key": temporary_path},
                    expires_in=3600,
                )
            except Exception:
                logger.exception(
                    "Error mientras se genera url pre firmada para reporte %s.",
                    report.name,
                )
                raise
            else:
                return presigned_url
            finally:
                clean_temporary(fp=temporary_path)
