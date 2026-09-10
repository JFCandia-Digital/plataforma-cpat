import logging
from flask import current_app, request, abort
from webargs.flaskparser import use_args
from cpat_api.modules.reporte.config.common import BaseConfig
from cpat_api.modules.reporte.config.extensions import queue
from cpat_api.modules.reporte.models.report import Report
from cpat_api.modules.reporte.service import REPORT_FILE_FORMATS
from cpat_api.modules.reporte.service.data_providers import (CAPFDataProviderCustom, PSDataProviderCustom, CDUDataProviderCustom, PERFIL,
                                        CTDataProviderCustom, CBDataProviderCustom, HAPFDataProviderCustom,
                                        CNADDataProviderCustom, CMNADataProviderCustom, CDRADataProviderCustom,
                                        CPADDataProviderCustom, INSTDataProviderCustom)
from cpat_api.modules.reporte.service.generators import XLSXCustom, CSVCustom, ZIPCustom, PDFCustom
from cpat_api.modules.reporte.schemas.extra import ReportFileAPIQueryParameters, UserScopeHeaders
from cpat_api.modules.reporte.schemas.report_schema import ReportFileSchema
from cpat_api.modules.reporte.utils.s3 import generate_presigned_url, upload_file
from cpat_api.modules.reporte.utils.helpers import build_report_filepath, clean_temporary, get_current_year
from cpat_api.modules.reporte.utils.queries import get_instituciones_por_id, get_mes_anio_brecha_instituciones
from flask.views import MethodView
from cpat_api.modules.reporte.config import db

logger = logging.getLogger(__name__)


class ReportFileContentCustom(MethodView):
    available_formats = REPORT_FILE_FORMATS
    data_provider_classes = {'CAPF': CAPFDataProviderCustom, 'PS': PSDataProviderCustom, 'CDU': CDUDataProviderCustom,
                             'CT': CTDataProviderCustom, 'CB': CBDataProviderCustom, 'CBZ': CBDataProviderCustom,
                             'CAPFZ': CAPFDataProviderCustom, 'HAPF': HAPFDataProviderCustom,
                             'CNAD': CNADDataProviderCustom, 'CMNA': CMNADataProviderCustom,
                             'CDRA': CDRADataProviderCustom, 'CPAD': CPADDataProviderCustom,
                             'INST': INSTDataProviderCustom}
    generator_classes = {'CSV': CSVCustom, 'XLSX': XLSXCustom, 'ZIP': ZIPCustom, 'PDF': PDFCustom}
    schema_class = ReportFileSchema

    @use_args(ReportFileAPIQueryParameters(), location='query')
    def get(self, query_params: dict, report_id: int):
        report = db.get_or_404(Report, report_id)
        oae      = request.headers.get('oae')
        profile  = request.headers.get('perfil') 
        file_format = str(query_params.get('_format', 'csv')).upper()
        filter_by = query_params.get('filters', '')
        year = query_params.get('year', get_current_year())
        period = query_params.get('period', None)
        month = query_params.get('month', None)

        logger.info(f'Year: {year}')

        data_provider_filters = {'year': year, 'institutions': filter_by, 'id': oae, 'perfil': profile, 'oae': oae,
                                 'period': period, 'month': month}
        j_timeout = 1800 if report.id == 7 else 1200
        job = queue.enqueue(self.generate_report_job, report.id, file_format, data_provider_filters,
                            job_timeout=j_timeout)
        return {'job_id': job.id}, 202
        #job = self.generate_report_job(report.id, file_format, data_provider_filters)
        #return {'job_id': job}, 202

    def generate_report_job(self, report_id: int, file_format: str, data_provider_filters: dict):

        with current_app.app_context():
            report = db.get_or_404(Report, report_id)
            reporte_acronimo = report.acronym.lower()
            supported_formats = report.supported_formats or []
            perfil = data_provider_filters["perfil"]
            institucion = data_provider_filters["institutions"].lower()

            if report.acronym.lower() == 'cb':
                data_institucion = get_instituciones_por_id(data_provider_filters.get("id", None))
                cod_seguimiento = (data_institucion['CODIGO'] or f"XX-XXX-XXXXX").replace('-', '')
                fecha = get_mes_anio_brecha_instituciones(data_provider_filters["period"],
                                                          data_provider_filters["oae"])
                temporary_path = ruta_archivo_brechas(codigo_seguimiento=cod_seguimiento, fecha=fecha, fmt='pdf')
            else:
                temporary_path = build_report_filepath(filename=report.name,
                                                       fmt=self.available_formats.get(file_format, ''))
            data_provider_class = self.data_provider_classes.get(report.acronym)

            if data_provider_class is None:
                abort(400, description=f'No se encontró un proveedor de datos '
                                   f'para el reporte {report.acronym}.')

            if perfil in [PERFIL.ADMINISTRADOR.value, PERFIL.COORDINADOR.value] \
                and reporte_acronimo == 'capf'\
                and institucion not in ["municipalidad", "nivel central"]:
                abort(400, description=f'Filtro no valido para el perfil actual')

            if reporte_acronimo in ['ps', 'cdu'] and perfil != PERFIL.ADMINISTRADOR.value:
                abort(400, description=f'Filtro no valido para el perfil actual')

            generator_class = self.generator_classes.get(file_format)
            if generator_class is None or file_format.lower() not in supported_formats:
                abort(412, description=f'Formato {file_format} no soportado.')

            data_provider = data_provider_class(filters=data_provider_filters)
            try:
                generator_class().generate_report(output_file=temporary_path, data_provider=data_provider)
            except Exception as e:
                logger.exception(f'Exception: {e}')
                logger.exception(f'Error al generar el reporte {report.name} con formato {file_format}.')
                abort(500, description=f'Error al generar el reporte {report.name} con formato '
                                   f'{file_format}.')

            try:
                upload_file(
                    bucket_name=BaseConfig.S3_REPORTS_BUCKET,
                    filepath=f'{BaseConfig.TMP_DIR}/{temporary_path}',
                    s3_key=temporary_path
                )
                presigned_url = generate_presigned_url(
                    client_method='get_object',
                    method_parameters={'Bucket': BaseConfig.S3_REPORTS_BUCKET, 'Key': temporary_path},
                    expires_in=3600
                )
            except Exception as e:
                logger.exception(f'Exception: {e}')
                logger.exception(f'Error mientras se genera url pre firmada para reporte {report.name}.')
                abort(500, description=f'Error al generar el link para el reporte {report.name}.')
            else:
                return presigned_url
            finally:
                clean_temporary(fp=temporary_path)
