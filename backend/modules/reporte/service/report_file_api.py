import logging
from flask import current_app
from webargs.flaskparser import use_args
from backend.modules.reporte.config import db
from backend.modules.reporte.config.common import BaseConfig
from backend.modules.reporte.config.extensions import queue
from backend.modules.reporte.models.report import Report
from backend.modules.reporte.service import REPORT_FILE_FORMATS
from backend.modules.reporte.service.data_providers import (
    CAPFDataProvider,
    CTDataProvider,
    DTIDataProvider,
    PSDataProvider,
)
from backend.modules.reporte.service.generators import (
    CSVReportGenerator,
    DTIReportGenerator,
    XLSXReportGenerator,
    ZIPReportGenerator,
)
from backend.modules.reporte.schemas.extra import ReportFileAPIQueryParameters, UserScopeHeaders
from backend.modules.reporte.schemas.report_schema import ReportFileSchema
from backend.modules.reporte.utils.s3 import generate_presigned_url, upload_file
from backend.modules.reporte.utils.helpers import build_report_filepath, clean_temporary, get_current_year
from flask.views import MethodView
from flask import abort

logger = logging.getLogger(__name__)

ADMIN_PRFL_ID = 1
GENERAL_GUEST_PRFL_ID = 6
MINISTERIAL_GUEST_PRFL_ID = 7


class ReportFileContent(MethodView):
    """
    Generate a report with certain specifications and return a URL to download.
    """

    available_formats = REPORT_FILE_FORMATS
    data_provider_classes = {
        "CAPF": CAPFDataProvider,
        "CT": CTDataProvider,
        "CDTI": DTIDataProvider,  # ID: 14
        "DTI": DTIDataProvider,
        "PS": PSDataProvider,
    }
    generator_classes = {"CSV": CSVReportGenerator, "XLSX": XLSXReportGenerator, "ZIP": ZIPReportGenerator}
    schema_class = ReportFileSchema

    @use_args(ReportFileAPIQueryParameters(), location="query")
    @use_args(UserScopeHeaders(), location="headers")
    def get(self, query_params: dict, headers: dict, report_id: int):
        """
        Retrieves a report file based on the given query parameters and headers.

        Args:
            query_params (dict): The query parameters for filtering the report data.
            headers (dict): The headers containing user scope information.
            report_id (int): The ID of the report to retrieve.

        Returns:
            dict: A dictionary containing the job ID for generating the report file.
        """
        report = db.get_or_404(Report, report_id)
        # Headers
        oae = headers["oae"]
        profile = headers["perfil"]

        # Query params
        file_format = str(query_params.get("_format", "csv")).upper()
        filter_by = query_params.get("filters", "")
        year = query_params.get("year", get_current_year())

        data_provider_filters = {"year": year}
        logger.info(f"Profile: {profile}.")
        if profile not in [ADMIN_PRFL_ID, GENERAL_GUEST_PRFL_ID]:
            # Si no es Admin o IM, solo vemos los datos de la OAE correspondiente
            # logger.info(f'Filtrando por OAE: {oae}')
            data_provider_filters["oae"] = oae
        # else:
        # Caso Admin o IM y IG, vemos los datos de todas las OAE

        # Filtro Municipios o Nivel Central
        data_provider_filters["institutions"] = filter_by

        # logger.info(f'Report.id para la generacion : {report.id}')
        # logger.info(f'File format para la generacion : {file_format}')
        # logger.info(f'Filtros para la generacion: {data_provider_filters}')
        # Enqueue the job
        job = queue.enqueue(self.generate_report_job, report.id, file_format, data_provider_filters)
        # Return job ID or reference to the client
        return {"job_id": job.id}, 202

    def generate_report_job(self, report_id: int, file_format: str, data_provider_filters: dict):
        """
        Generates a report job based on the given parameters.

        Args:
            report_id (int): The ID of the report.
            file_format (str): The format of the report file.
            data_provider_filters (dict): The filters to be applied to the data provider.

        Returns:
            str: The presigned URL for the generated report file.

        Raises:
            NotFound: If the report with the given ID is not found.
            BadRequest: If no data provider is found for the report acronym.
            PreconditionFailed: If the file format is not supported.
            InternalServerError: If there is an error while generating the report or the presigned URL.
        """
        with current_app.app_context():
            report = db.get_or_404(Report, report_id)
            supported_formats = report.supported_formats or []

            temporary_path = build_report_filepath(
                filename=report.name, fmt=self.available_formats.get(file_format, "")
            )
            data_provider_class = self.data_provider_classes.get(report.acronym)
            if data_provider_class is None:
                abort(400, message=f"No se encontró un proveedor de datos para el reporte {report.acronym}.")

            generator_class = self.generator_classes.get(file_format)
            if generator_class is None or file_format.lower() not in supported_formats:
                abort(412, message=f"Formato {file_format} no soportado.")

            data_provider = data_provider_class(filters=data_provider_filters)
            try:
                if isinstance(data_provider, DTIDataProvider):
                    generator_class = DTIReportGenerator if report.acronym == "DTI" else generator_class
                    generator_class().generate_report(output_file=temporary_path, data_provider=data_provider)
                else:
                    generator_class().generate_report(output_file=temporary_path, data_provider=data_provider)
            except Exception:
                logger.exception(f"Error while generating report {report.name} with format {file_format}.")
                abort(500, message=f"Error al generar el reporte {report.name} con formato {file_format}.")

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
                # logger.info(f'Generated presigned url for report {report.name}.')

            except Exception as e:
                logger.exception(f"Error while generating presigned url for report {report.name}.")
                logger.exception(str(e))
                # Handle exceptions and update job status
                abort(500, message=f"Error al generar el link para el reporte {report.name}.")
            else:
                return presigned_url
            finally:
                clean_temporary(fp=temporary_path)
