import logging
from cpat_api.modules.reporte.config.extensions import queue
from flask import jsonify, request
from flask.views import MethodView
from flask_smorest import Blueprint, abort
from cpat_api.modules.reporte.service.report_api import ReportDetail, ReportList
from cpat_api.modules.reporte.service.report_file_api import ReportFileContent
from cpat_api.modules.reporte.service.report_file_api_custom import ReportFileContentCustom
from cpat_api.modules.reporte.service.statistic import StatisticDetail, StatisticGeneral
from cpat_api.modules.reporte.utils.queries import get_estadisticas, get_statictis_general
from cpat_api.modules.reporte.utils.s3 import resign_s3_get_url
from cpat_api.modules.reporte.service.ct_export import safe_job_error

blp = Blueprint("Reporte", __name__, description="Servicion de Reporte")

@blp.route('/')
def hello():
    return 'Servicio de Reportes"!'


@blp.route('/reports/jobs/<string:job_id>', methods=['GET'])
def get_job_status(job_id):
    job = queue.fetch_job(job_id)
    if job is None:
        response_object = {'status': 'error', 'result': None, 'error': 'No se encontró el trabajo.'}
    else:
        result = job.result
        status = job.get_status()
        if status == "finished" and isinstance(result, str):
            try:
                result = resign_s3_get_url(result)
            except Exception:
                logging.exception("No se pudo re-firmar el enlace del reporte %s", job_id)
        response_object = {
            'status': status,
            'result': result,
            'error': safe_job_error(job) if status == 'failed' else None,
        }
    return response_object, 200



"""
@blp.route('/reports/estadisticas/<int:statistic_id>', methods=['GET'])
def get_statistics(statistic_id=None):
    headers = request.headers
    result = get_estadisticas(id_institucion=statistic_id)
    if result:
        return result, 200
    else:
        return {}, 404


@blp.route('/reports/estadisticas/generales/<int:oae_id>', methods=['GET'])
def get_statistics_general(oae_id=None):
    headers = request.headers
    result = get_statictis_general(oae_id)
    if result:
        return result, 200
    else:
        return {}, 404
"""

# Reports
blp.route('/reports')(ReportList)
# Report Detail
blp.route('/reports/<int:report_id>')(ReportDetail)
# Report File Content
#blp.route('/reports/<int:report_id>/content')(ReportFileContent) old->api.add_resource(ReportFileContent, '/reports/<int:report_id>/content')
blp.route('/reports/<int:report_id>/content')(ReportFileContentCustom)
# Statistic
blp.route('/reports/statistics')(StatisticDetail)
blp.route('/reports/statistics/<int:statistic_id>')(StatisticDetail)
blp.route('/reports/statistics/general/<int:oae_id>')(StatisticGeneral)
# Report File Content
#blp.route('/reports/<int:report_id>/file/content')(ReportFileContentCustom) old->api.add_resource(ReportFileContentCustom, '/reports/<int:report_id>/file/content')





