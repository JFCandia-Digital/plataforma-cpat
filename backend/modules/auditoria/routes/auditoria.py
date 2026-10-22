import json, logging
from flask_cors import CORS
from waitress import serve
from backend.modules.auditoria.models.validate import (
    SecurityHeaders,
    ValidateQueryStringFilter,
    ValidateQueryStringDetail,
    ValidateQueryStringPagination,
    ValidateQueryStringSorting
)
from flask import Flask, Response
from flask_smorest import Blueprint
from backend.modules.auditoria.utils.fechas import validate_date
from webargs.flaskparser import use_args
from backend.modules.auditoria.utils.auditoria import Auditoria, AuditException
from werkzeug.exceptions import UnprocessableEntity
from backend.shared.check_permission import check_permission
from backend.shared.constantes import PermissionEnum, ModuleEnum

app = Blueprint("Auditoria", __name__, description="Auditoria")

@app.route('/', methods=['GET'])
def health():
    return 'Auditoria funcionando!.'

@app.errorhandler(UnprocessableEntity)
def handle_not_found_error(e):
    Response.content_type = 'application/json'
    response = json.dumps({'message': [ str(e) ]})
    return response , 422

@app.errorhandler(Exception)
def error_servicio(e):
    from backend.shared.error_handler.http_errors import http_for_uncaught
    mapped = http_for_uncaught(e)
    if mapped:
        return mapped
    logging.exception(f'Error interno del servicio {e}')
    return {"message": "Error interno del servicio"}, 500

@app.errorhandler(AuditException)
def error_servicio(e):
    logging.exception(f'Error interno del servicio: {e}')
    return {"message": "Error interno del servicio:"}, 500


@app.route('/auditoria/registros', methods=['GET'])
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT)
@use_args(SecurityHeaders(),location="headers")
@use_args(ValidateQueryStringFilter(), location='query')
@use_args(ValidateQueryStringPagination(), location='query')
@use_args(ValidateQueryStringSorting(), location='query')
def audit_register(headers, params, pages, sorting):
    """
    Servicio que retorna un listado de todos los registros de auditoria.
    """
    if params['fecha_inicio'] and params['fecha_fin']:
        status_fecha = validate_date(params['fecha_inicio'], params['fecha_fin'])
        if status_fecha != True:
            return status_fecha, 400
    auditoria = Auditoria()
    resultado = auditoria.read_audit_register(
        filtro=params,
        paginacion=pages,
        order_by=sorting['order_by'],
        order_dir=sorting['order_dir']
    )
    return resultado


@app.route('/auditoria/registros/detalle', methods=['GET'])
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT)
@use_args(SecurityHeaders(),location="headers")
@use_args(ValidateQueryStringDetail(), location='query')
def audit_register_detail(headers,args):
    """
    Servicio que retorna el detalle de un registro de auditoria determinado
    """
    registro_id = args['registro_id']
    auditoria = Auditoria()
    resultado = auditoria.read_audit_register_detail(registro_id)
    return resultado


@app.route('/auditoria/filtros/seccion', methods=['GET'])
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT)
@use_args(SecurityHeaders(),location="headers")
def audit_filter_section(headers):
    """
    Servicio que retorna las secciones para utilizar 
    en los filtros del modulo de auditoría
    """
    auditoria = Auditoria()
    resultado = auditoria.filter_section()
    return resultado

