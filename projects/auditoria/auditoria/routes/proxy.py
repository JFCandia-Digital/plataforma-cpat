from flask import Flask, Response
from flask_cors import CORS
import logging
from waitress import serve
from models.validate import (
    SecurityHeaders,
    ValidateQueryStringFilter,
    ValidateQueryStringDetail,
    ValidateQueryStringPagination,
    ValidateQueryStringSorting
)
from webargs.flaskparser import use_args
from werkzeug.exceptions import UnprocessableEntity
from utils.fechas import validate_date
import json
from utils.auditoria import Auditoria, AuditException
from flask_talisman import Talisman
from flask_smorest import Blueprint

blp = Blueprint("Auditoria", __name__, description="Auditoria")

logger = logging.getLogger(__name__)
logger.info('Activado nivel INFO')
logger.debug('Activado nivel DEBUG')
logger.error('Activado nivel ERROR')


@blp.route('/', methods=['GET'])
def health():
    return 'Aplicacion auditoria funcionando!!!.'

@blp.errorhandler(UnprocessableEntity)
def handle_not_found_error(e):
    Response.content_type = 'application/json'
    response = json.dumps({'message': [ str(e) ]})
    return response , 422

@blp.errorhandler(Exception)
def error_servicio(e):
    logging.exception(f'Error interno del servicio {e}')
    return {"message": "Error interno del servicio"}, 500

@blp.errorhandler(AuditException)
def error_servicio(e):
    logging.exception(f'Error interno del servicio: {e}')
    return {"message": "Error interno del servicio:"}, 500


@blp.route('/auditoria/registros', methods=['GET'])
@use_args(SecurityHeaders(),location="headers")
@use_args(ValidateQueryStringFilter(), location='query')
@use_args(ValidateQueryStringPagination(), location='query')
@use_args(ValidateQueryStringSorting(), location='query')
def audit_register(headers, params, pages, sorting):
    """
    Servicio que retorna un listado de todos los registros de auditoria.
    """
    logger.info('Parametros recibidos en querstring para filtros:')
    logger.info(f'{params}')

    logger.info('Parametros recibidos en querstring para paginacion:')
    logger.info(f'{pages}')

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

@blp.route('/auditoria/registros/detalle', methods=['GET'])
@use_args(SecurityHeaders(),location="headers")
@use_args(ValidateQueryStringDetail(), location='query')
def audit_register_detail(headers,args):
    """
    Servicio que retorna el detalle de un registro de auditoria determinado
    """
    registro_id = args['registro_id']

    auditoria = Auditoria()
    resultado = auditoria.read_audit_register_detail(registro_id)
    logger.info(f'Detalle del registro: {resultado}')
    return resultado


@blp.route('/auditoria/filtros/seccion', methods=['GET'])
@use_args(SecurityHeaders(),location="headers")
def audit_filter_section(headers):
    """
    Servicio que retorna las secciones para utilizar 
    en los filtros del modulo de auditoría
    """

    auditoria = Auditoria()
    resultado = auditoria.filter_section()
    logger.info(f'Filtros: {resultado}')
    return resultado


def create_app():
    """
    Esta función se usa solo para entorno productivo. No eliminar por que 
    es llamada por el servicio waitress.
    """
    return app
