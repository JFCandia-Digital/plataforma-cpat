import os, datetime
from flask import redirect, request, Flask, Response, jsonify, g, make_response, send_file, has_request_context
from flask_smorest import Blueprint, abort

# from flask_jwt_extended import create_access_token, create_refresh_token
import json, logging
from datetime import datetime
from backend.modules.administracion.exceptions.custom_exceptions import S3ObjectNotFound, S3ActionsException
from backend.modules.administracion.endpoints import (
    bulk_load_endpoints,
    groups_endpoints,
    institutions_endpoints,
    periods_endpoints,
    profiles_endpoints,
    users_endpoints,
    process_periods_institutions_endpoint,
    questions_endpoints,
)
from backend.modules.administracion.models import (
    db_manager_bulk_load,
    db_manager_groups,
    db_manager_institutions,
    db_manager_periods,
    db_manager_profiles,
    db_manager_users,
    db_manager_process,
    db_manager_questions,
)
from backend.modules.administracion.utils.logger import logger_decorator
from backend.modules.administracion.utils.s3_actions import get_s3_url
from backend.modules.administracion.validations import (
    security_validations,
    validate_bulk_load,
    validate_groups,
    validate_institutions,
    validate_periods,
    validate_profiles,
    validate_users,
    audit_period,
    validate_questions,
)
from waitress import serve
from webargs.flaskparser import use_args, parser
from werkzeug.exceptions import UnprocessableEntity
from werkzeug.datastructures import MultiDict
from backend.shared.auditoria_service.collector import AuditContext
from backend.shared.auditoria_service.auditoria import Auditoria
from backend.shared.periodos import obtener_estado_periodo
from backend.modules.caracterizacion.bussines.formulario import verificar_registros
from backend.modules.administracion.utils.correo_template import agregar_firma_correos
from backend.modules.administracion.utils.create_cron_job import (
    agregar_tarea_programada_notificaciones,
    eliminar_tarea_programada_notificaciones,
    create_cron_job,
    obtener_estado_tarea_programada_historico,
    ejecucion_primera_vez_historico,
    mostrar_tareas_programadas,
    eliminar_tarea_programada_por_id as borrar_tarea_programada_por_id,
)
from backend.modules.caracterizacion.bussines.tarea_nocturna import programar_tarea_nocturna, existe_tarea_nocturna
from backend.modules.administracion.notificaciones.notificacion import find_auto_notifications
from backend.modules.administracion.notificaciones.models import Notification
from backend.modules.administracion.notificaciones.encryptors import Base64NotificationEncryptor
from backend.modules.administracion.notificaciones.services import DGDEmailNotificationService
from flask_jwt_extended import jwt_required
from backend.shared.jwt_connector.connector import verificar_token_en_before_request
from backend.shared.check_permission import check_permission
from backend.shared.constantes import PermissionEnum, ModuleEnum
from backend.modules.administracion.utils.helpers import strip_html
from backend.modules.auditoria.utils.detail_builder import _build_user_profile_change_detail
from marshmallow import ValidationError

logger = logging.getLogger(__name__)
audit = AuditContext(queue_name=os.getenv("QUEUE_NAME_AUDIT", "auditoria"))

blp = Blueprint("Administracion", __name__, description="Operaciones de reporte")
application_json = "application/json"

# Hashmap for names of months in english into spanish
MONTHS_MAP = {
    "January": "enero",
    "February": "febrero",
    "March": "marzo",
    "April": "abril",
    "May": "mayo",
    "June": "junio",
    "July": "julio",
    "August": "agosto",
    "September": "septiembre",
    "October": "octubre",
    "November": "noviembre",
    "December": "diciembre",
}


def build_response(response: dict, status_code: int):
    """
    Builds a response object with the given response and status code.

    Args:
        response (dict): The response data to be returned.
        status_code (int): The status code to be returned.

    Returns:
        Response: The response object with the given response and status code.

    Examples:
        >>> build_response({'message': 'Hello, World!'}, 200)
    """
    # logging.info(f'RESPONSE BUILD: {response}')

    # Convert sets to lists for JSON serialization
    response = convert_sets_to_lists(response)

    # logging.info(f'RESPONSE AFTER CONVERSION: {response}')

    return make_response(jsonify(response), status_code)


def convert_sets_to_lists(obj):
    """
    Recursively convert sets to lists in a dictionary or a list.
    """
    if isinstance(obj, set):
        return list(obj)
    elif isinstance(obj, dict):
        return {key: convert_sets_to_lists(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_sets_to_lists(element) for element in obj]
    else:
        return obj


@blp.errorhandler(UnprocessableEntity)
@logger_decorator
def handle_exception(e):
    error = str(e.description).replace("'", '"')
    response = json.loads(error)
    Response.content_type = application_json
    return response, 422


@blp.errorhandler(S3ObjectNotFound)
@logger_decorator
def handle_s3_object_not_found(e):
    return build_response({"archivo": [str(e)]}, 404)


@blp.errorhandler(S3ActionsException)
@logger_decorator
def handle_s3_action_error(e):
    return build_response({"s3": [str(e)]}, 500)


@parser.error_handler
@logger_decorator
def handle_request_parsing_error(err, req, schema, *, error_status_code, error_headers):
    """
    Este handler procesa errores especificos del parser Flask/Marshmellow
    """
    logging.error(err)
    logging.error(schema)
    logging.error(error_status_code)
    logging.error(req)
    logging.error(error_headers)
    raise UnprocessableEntity(err)


###################

### Before request

###################


@blp.before_request
@use_args(audit_period.AuditPeriod(), location="query")
def before_request_function(args):
    """
    Used for saving the Period ID and user and period IDs from the endpoints
    in the Audit module.

    Gets the current period ID from the query string. Finally,
    it sets the Period ID in the app context for the Audit module.
    """
    # validacion del token para que no genere error cuando expira
    error_response = verificar_token_en_before_request()
    if error_response:
        # evitamos el error 500
        return error_response
    logging.debug("Obteniendo datos para auditoria...")
    logging.debug(f"request.path: {request.path}")
    current_cpat_period_id = request.args.get("current_cpat_period", 0)
    current_cpat_period_id = None if current_cpat_period_id in [0, "undefined"] else current_cpat_period_id
    logging.debug(f"current_cpat_period_id: {current_cpat_period_id}")
    g.data = {"current_cpat_period": current_cpat_period_id}
    # Convert request.args to a mutable MultiDict before attempting to modify it.
    mutable_args = MultiDict(request.args)

    # Remove 'current_cpat_period' from query string, since it's used only for auditing purposes.
    mutable_args.pop("current_cpat_period", None)

    # Update the request.args with the modified MultiDict.
    request.args = mutable_args

    # Extract user_id from the URL parameter for '/usuarios/<user_id>' endpoint.
    if request.path.startswith("/usuarios") and request.method in ["PUT", "PATCH", "DELETE"]:
        user_id = request.view_args.get("user_id")
        if user_id:
            g.data["id_record"] = user_id

    # Extract rut from body for '/usuarios' endpoint.
    elif request.path == "/usuarios" and request.method == "POST":
        logging.debug("Procesando request de POST a '/usuarios'")
        g.data["id_record"] = request.json.get("rut")

    # Extract period_id from the URL parameter for '/periodos/<period_id>'.
    period_id = request.view_args.get("period_id")
    if period_id:
        g.data["id_record"] = period_id

    logging.debug(f"g.data: {g.data}")


#######################

### End before request

#######################


@blp.route("/")
@jwt_required()
def health():
    return "Aplicacion funcionando."


@blp.route("/instituciones", defaults={"oae_id": None}, methods=["GET"])
@blp.route("/instituciones/<oae_id>", methods=["GET"])
@use_args(security_validations.SecurityValidations(), location="headers")
@logger_decorator
@jwt_required()
@check_permission(
    PermissionEnum.READ_ALL, (ModuleEnum.MANAGEMENT, ModuleEnum.HOME, ModuleEnum.RECORDS, ModuleEnum.TEAM)
)
def get_institutions(headers, oae_id):
    """
    Obtiene todas las instituciones o una por su id
    """
    errors = validate_institutions.ValidateQueryStringsInstitutions().validate(request.args)
    if errors:
        return build_response(errors, 400)
    endpoints = institutions_endpoints.InstitutionsEndpoints(db_manager_institutions.DBInstitutionsManager)
    response, status_code = endpoints.get(oae_id=oae_id, query_string_params=request.args)
    return build_response(response, status_code)


@blp.route("/instituciones", methods=["POST"])
@use_args(security_validations.SecurityValidations(), location="headers")
@logger_decorator
@jwt_required()
@check_permission(PermissionEnum.CREATE, ModuleEnum.MANAGEMENT)
def create_institution(headers):
    """
    Crea instituciones
    """
    endpoints = institutions_endpoints.InstitutionsEndpoints(db_manager_institutions.DBInstitutionsManager)
    response, status_code = endpoints.post()
    return build_response(response, status_code)


@blp.route("/instituciones/<oae_id>", methods=["PUT"])
@use_args(security_validations.SecurityValidations(), location="headers")
@logger_decorator
@jwt_required()
@check_permission(PermissionEnum.UPDATE, ModuleEnum.MANAGEMENT)
def update_institution(headers, oae_id):
    """
    Actualiza los datos de una institución
    """
    body = get_body_from_request(request)
    errors = validate_institutions.ValidateModInstitutions().validate(body)
    if errors:
        return build_response(errors, 400)
    endpoints = institutions_endpoints.InstitutionsEndpoints(db_manager_institutions.DBInstitutionsManager)
    response, status_code = endpoints.put(oae_id=oae_id, body=body)
    return build_response(response, status_code)


@blp.route("/perfiles", defaults={"perfil_id": None}, methods=["GET"])
@blp.route("/perfiles/<perfil_id>", methods=["GET"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, (ModuleEnum.MANAGEMENT, ModuleEnum.TEAM))
@logger_decorator
def get_profiles(headers, perfil_id):
    """
    Obtiene todos los perfiles o uno por su id
    """
    endpoints = profiles_endpoints.ProfilesEndpoints(db_manager_profiles.DBProfilesManager)
    response, status_code = endpoints.get(profile_id=perfil_id)
    return build_response(response, status_code)


@blp.route("/perfiles/<perfil_id>", methods=["PUT"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.UPDATE, ModuleEnum.MANAGEMENT)
@logger_decorator
def update_profile(headers, perfil_id):
    """
    Actualiza los permisos de un perfil por módulo
    """
    body = get_body_from_request(request)
    errors = {"body": ["El body debe ser una lista."]} if not isinstance(body, list) else {}
    if not errors:
        errors = {body.index(module): validate_profiles.ValidateModProfiles().validate(module) for module in body}
    if [value for value in errors.values() if value]:
        return build_response(errors, 400)
    endpoints = profiles_endpoints.ProfilesEndpoints(db_manager_profiles.DBProfilesManager)
    response, status_code = endpoints.put(profile_id=perfil_id, body=body)
    return build_response(response, status_code)


@logger_decorator
def connect_to_content_services(json_notification):
    try:
        response, status_code = send_auto_notification(json_notification)
        if status_code == 200:
            return 200, response
        else:
            return 503, response
    except Exception as e:
        logging.exception(f"ha ocurrido un error {e}")
        return 503, response


@logger_decorator
def send_data_to_notificator(notification_id: int, subject_parameters: dict, status_code: int = None, **kwargs) -> None:
    """
    Segun la accion, se deben enviar los datos necesarios.
    """
    json_notification = {}
    if notification_id == 1:
        if status_code == 200:
            json_notification = {
                "notificationId": notification_id,
                "bodyParameters": {"nombre": kwargs["nombre"], "perfil": kwargs["perfil_name"]},
                "subjectParameters": subject_parameters,
                "recipients": [kwargs["correo"]],
            }
    elif notification_id == 2:
        if status_code == 200:
            json_notification = {
                "notificationId": notification_id,
                "bodyParameters": {},
                "subjectParameters": subject_parameters,
                "recipients": [kwargs["correo"]],
            }
    elif notification_id == 3:
        json_notification = {
            "notificationId": notification_id,
            "bodyParameters": {},
            "subjectParameters": {"mes": subject_parameters},
            "recipients": [mail["correo"] for mail in kwargs["mails"]],
        }
    elif notification_id in [4, 5, 6, 7, 8, 9]:
        json_notification = {
            "notificationId": notification_id,
            "bodyParameters": {},
            "subjectParameters": subject_parameters,
            "recipients": [mail["correo"] for mail in kwargs["mails"]],
        }

    # connect_to_content_services(json_notification)
    return connect_to_content_services(json_notification)


@blp.route("/usuarios", methods=["GET"])
@use_args(security_validations.UserSecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT)
@audit.web_audit(seccion="administracion/usuarios", method_to_filter=["GET"])
@logger_decorator
def get_users(headers):
    """
    Lista los usuarios
    """
    logging.info("ALL /usuarios/<user_id>")
    endpoints = users_endpoints.UsersEndpoints(db_manager_users.DBUsersManager)
    errors = validate_users.ValidateQueryStringUsers().validate(request.args)
    if errors:
        return errors, 400
    response, status_code = endpoints.get(rut=None, params=request.args)
    return build_response(response, status_code)


@blp.route("/usuarios/<user_id>", methods=["GET"])
@use_args(security_validations.UserSecurityValidations(), location="headers")
@jwt_required()
# El login y Manager.vue piden los datos del propio usuario sin perfil ni oae.
@check_permission(PermissionEnum.READ_ALL, (ModuleEnum.MANAGEMENT, ModuleEnum.TEAM), self_param="user_id")
@audit.web_audit(seccion="administracion/usuarios", method_to_filter=["GET"])
@logger_decorator
def get_user(headers, user_id):
    """
    Obtiene un usuario por su rut
    """
    logging.info("ALL /usuarios/<user_id>")
    endpoints = users_endpoints.UsersEndpoints(db_manager_users.DBUsersManager)
    errors = validate_users.ValidateQueryStringUsers().validate(request.args)
    if errors:
        return errors, 400
    response, status_code = endpoints.get(rut=user_id, params=request.args)
    if status_code == 200:
        filtrado = validate_users.filtrar_usuario_visible(
            response, user_id, headers["rut"], request.headers.get("perfil"), request.headers.get("oae")
        )
        if filtrado is None:
            return build_response({"message": "Usuario no encontrado."}, 404)
        response = filtrado
    return build_response(response, status_code)


@blp.route("/usuarios", methods=["POST"])
@use_args(security_validations.UserSecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.CREATE, (ModuleEnum.MANAGEMENT, ModuleEnum.TEAM))
@audit.web_audit(seccion="administracion/notificacion/automatica", method_to_filter=["GET"], audit_after=True)
@logger_decorator
def create_user(headers):
    """
    Crea un usuario y le notifica por correo
    """
    logging.info("ALL /usuarios/<user_id>")
    logging.info("usuario creado")
    body = get_body_from_request(request)
    headers["oae"] = request.headers.get("oae")
    endpoints = users_endpoints.UsersEndpoints(db_manager_users.DBUsersManager)
    errors = validate_users.ValidateCreateUsers().validate(body)
    if errors:
        return build_response(errors, 400)
    response, status_code = endpoints.post(body=body, headers=headers)
    if status_code == 200:
        status, msg = send_data_to_notificator(
            status_code=status_code,
            notification_id=1,
            subject_parameters={},
            correo=endpoints.db_manager.user_data.get("correo"),
            nombre=endpoints.db_manager.user_data.get("nombres"),
            perfil_name=endpoints.db_manager.user_data.get("perfil_name", {}).get("nombre"),
        )
        g.data = {"status": status, "notification_msg": response if status != 200 else ""}
    return build_response(response, status_code)


@blp.route("/usuarios/<user_id>", methods=["PUT"])
@use_args(security_validations.UserSecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.UPDATE, (ModuleEnum.MANAGEMENT, ModuleEnum.TEAM))
@audit.web_audit(seccion="administracion/usuarios", method_to_filter=["GET"])
@logger_decorator
def update_user(headers, user_id):
    """
    Actualiza los datos de un usuario
    """
    logging.info("ALL /usuarios/<user_id>")
    body = get_body_from_request(request)
    endpoints = users_endpoints.UsersEndpoints(db_manager_users.DBUsersManager)
    try:
        validated_body = validate_users.ValidateModUsers().load(body)
    except validate_users.ValidationError as err:
        return build_response(err.messages, 400)
    headers["perfil"] = request.headers.get("perfil")
    headers["oae"] = request.headers.get("oae")
    response, status_code = endpoints.put(rut=user_id, body=validated_body, headers=headers)
    return build_response(response, status_code)


@blp.route("/usuarios/<user_id>", methods=["PATCH"])
@use_args(security_validations.UserSecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.UPDATE, ModuleEnum.TEAM)
@audit.web_audit(seccion="administracion/usuarios", method_to_filter=["GET"], audit_after=True)
@logger_decorator
def update_user_profile(headers, user_id):
    """
    Actualiza el perfil de un usuario
    """
    logging.info("ALL /usuarios/<user_id>")
    body = get_body_from_request(request)
    headers["oae"] = request.headers.get("oae")
    endpoints = users_endpoints.UsersEndpoints(db_manager_users.DBUsersManager)
    errors = validate_users.ValidateModUserProfile().validate(body)
    if errors:
        return build_response(errors, 400)
    rechazo = validate_users.validar_cambio_perfil(
        body,
        headers["oae"],
        perfil_header=request.headers.get("perfil"),
        rut_objetivo=user_id,
        rut_solicitante=request.headers.get("rut"),
    )
    if rechazo:
        return build_response(*rechazo)
    response, status_code = endpoints.patch(rut=user_id, body=body, headers=headers)
    detail = _build_user_profile_change_detail(
        oae_id=body.get("oae_id"),
        perfil_id_anterior=body.get("perfil_id"),
        perfil_id_nuevo=body.get("a_perfil_id"),
    )
    body.clear()
    body.update(detail)
    return build_response(response, status_code)


@blp.route("/usuarios/<user_id>", methods=["DELETE"])
@use_args(security_validations.UserSecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.DELETE, (ModuleEnum.MANAGEMENT, ModuleEnum.TEAM))
@audit.web_audit(seccion="administracion/notificacion/automatica", method_to_filter=["GET"], audit_after=True)
@logger_decorator
def delete_user(headers, user_id):
    """
    Quita un perfil a un usuario y le notifica por correo
    """
    logging.info("ALL /usuarios/<user_id>")
    endpoints = users_endpoints.UsersEndpoints(db_manager_users.DBUsersManager)
    errors = validate_users.ValidateDeleteUser().validate(request.args)
    if errors:
        return build_response(errors, 400)
    rechazo = validate_users.validar_quitar_perfil(
        request.args["oae_id"], request.args["perfil_id"], request.headers.get("perfil"), request.headers.get("oae")
    )
    if rechazo:
        return build_response(*rechazo)
    response, status_code = endpoints.delete(
        rut=user_id, oae_id=request.args["oae_id"], profile_id=request.args["perfil_id"]
    )
    if status_code == 200:
        recipient_email = endpoints.db_manager.user_data.get("correo")
        status, response = send_data_to_notificator(
            status_code=status_code,
            notification_id=2,
            subject_parameters={},
            correo=recipient_email,
        )
        g.data = getattr(g, "data", {})
        g.data.update(
            {
                "status": status,
                "recipient": recipient_email,
            }
        )
    return build_response(response, status_code)


@blp.route("/usuarios/instituciones", methods=["POST"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT)
@logger_decorator
def postUsersInstitutions(headers):
    """
    Funcion que se encarga de listas usuarios por perfiles y tipo de institución
    """
    body = get_body_from_request(request)
    users = db_manager_users.DBUsersManager()
    response, status_code = users.get_users_institutions(body=body)
    return build_response(response, status_code)


@blp.route("/grupos", methods=["GET"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
# Lo llama la cabecera (HeaderUser) desde cualquier pantalla, incluso las que no son módulo.
@check_permission(PermissionEnum.READ_ALL, tuple(ModuleEnum), fallback_module=ModuleEnum.HOME)
@logger_decorator
def get_groups(headers):
    """
    Obtiene los integrantes del equipo de la institución
    """
    endpoints = groups_endpoints.GroupsEndpoints(db_manager_groups.DBGroupsManager)
    response, status_code = endpoints.get(headers=headers, params=request.args)
    return build_response(response, status_code)


@blp.route("/grupos", methods=["DELETE"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.DELETE, ModuleEnum.TEAM)
@audit.web_audit(seccion="administracion/notificacion/automatica", method_to_filter=["GET"], audit_after=True)
@logger_decorator
def delete_group_member(headers):
    """
    Quita a un integrante del equipo
    """
    errors = validate_groups.ValidateGroup().validate(request.args)
    if errors:
        return build_response(errors, 400)

    error_permiso = validate_users.validar_quitar_perfil(
        oae_id=headers["oae"],
        perfil_id=request.args["perfil_id"],
        perfil_header=headers["perfil"],
        oae_header=headers["oae"],
    )
    if error_permiso:
        body, status = error_permiso
        return build_response(body, status)

    endpoints = groups_endpoints.GroupsEndpoints(db_manager_groups.DBGroupsManager)
    response, status_code = endpoints.delete(
        rut=request.args["rut"], perfil_id=request.args["perfil_id"], headers=headers
    )
    recipient_email = endpoints.db_manager.user_data.get("correo")
    if status_code == 204:
        status, response = send_data_to_notificator(
            status_code=200,
            notification_id=2,
            subject_parameters={},
            correo=recipient_email,
        )
        g.data = getattr(g, "data", {})
        g.data.update(
            {
                "status": status,
                "recipient": recipient_email,
            }
        )
    return build_response(response, status_code)


@blp.route("/grupos", methods=["PATCH"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.UPDATE, ModuleEnum.TEAM)
@logger_decorator
def update_group(headers):
    """
    Actualiza los integrantes del equipo
    """
    body = get_body_from_request(request)
    errors = validate_groups.ValidateGroup().validate(body)
    if errors:
        return build_response(errors, 400)
    endpoints = groups_endpoints.GroupsEndpoints(db_manager_groups.DBGroupsManager)
    response, status_code = endpoints.patch(body=body, headers=headers)
    return build_response(response, status_code)


@logger_decorator
def verify_registries_complete_service(headers):
    try:
        all_registries_complete = verificar_registros(int(headers.get("oae")))
    except Exception:
        # Service fail
        logger.exception(f"Error al verificar registros de caracterizacion: {Exception}")
        return False
    if all_registries_complete is not True:
        # Transactions not completed
        return False
    return True


def get_body_from_request(request):
    body_ = None
    if request.headers.get("Content-Type") == application_json:
        body_ = request.json
    return body_


def notification_handler(body, endpoints):
    """
    Maneja los diferentes datos que se requieren para
    las diferentes notificacion
    """
    now = datetime.now()
    fecha = now.strftime("%d-%m-%Y %H:%M:%S")
    logging.info(f"obteniendo data para armar llamadas - {fecha}")
    logging.info(f"estado: {body['estado']}")
    if body["estado"] == 5 or body["estado"] == 2:  # Enviado por el CTD
        if body["estado"] == 2:
            send_data_to_notificator(
                notification_id=9 if body["estado"] == 5 else 4,
                subject_parameters={},
                mails=endpoints.db_manager.autoridad_inst_mails,
            )
        # 2nd
        send_data_to_notificator(
            notification_id=9 if body["estado"] == 5 else 5, subject_parameters={}, mails=endpoints.db_manager.ctd_mails
        )
        # 3rd
        send_data_to_notificator(
            notification_id=9 if body["estado"] == 5 else 6,
            subject_parameters={},
            mails=endpoints.db_manager.editors_mails,
        )
    elif body["estado"] == 3:  # Rechazado por la autoridad
        send_data_to_notificator(notification_id=7, subject_parameters={}, mails=endpoints.db_manager.ctd_mails)
    elif body["estado"] == 4:  # Aprobado por la autoridad
        # 1st
        send_data_to_notificator(
            notification_id=8,
            subject_parameters={
                "institucion": endpoints.db_manager.oae_name,
                "mes": endpoints.db_manager.oae_current_period_month_name,
            },
            mails=endpoints.db_manager.autoridad_inst_mails,
        )
        # 2nd
        send_data_to_notificator(
            notification_id=8,
            subject_parameters={
                "institucion": endpoints.db_manager.oae_name,
                "mes": endpoints.db_manager.oae_current_period_month_name,
            },
            mails=endpoints.db_manager.ctd_mails,
        )
        # 3rd
        send_data_to_notificator(
            notification_id=8,
            subject_parameters={
                "institucion": endpoints.db_manager.oae_name,
                "mes": endpoints.db_manager.oae_current_period_month_name,
            },
            mails=endpoints.db_manager.editors_mails,
        )


@blp.route("/periodos", defaults={"period_id": None}, methods=["GET"])
@blp.route("/periodos/<period_id>", methods=["GET"])
@blp.route("/periodos/<period_id>/oaes", methods=["GET"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, (ModuleEnum.MANAGEMENT, ModuleEnum.HOME))
@audit.web_audit(seccion="administracion/periodos", method_to_filter=["GET"])
@logger_decorator
def get_periods(headers, period_id):
    """
    Obtiene los periodos, uno por su id o sus instituciones
    """
    endpoints = periods_endpoints.PeriodsEndpoints(db_manager_periods.DBPeriodsManager)
    response, status_code = endpoints.get(period_id=period_id, path=request.path)
    return build_response(response, status_code)


@blp.route("/periodos", methods=["POST"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.CREATE, ModuleEnum.MANAGEMENT)
@audit.web_audit(seccion="administracion/periodos", method_to_filter=["GET"])
@logger_decorator
def create_period(headers):
    """
    Crea un periodo y programa sus tareas de apertura y cierre
    """
    body = get_body_from_request(request)
    endpoints = periods_endpoints.PeriodsEndpoints(db_manager_periods.DBPeriodsManager)
    errors = validate_periods.ValidateCreatePeriods().validate(body)
    if errors:
        return build_response(errors, 400)
    response, status_code = endpoints.post(body=body, headers=headers)

    if status_code == 200:
        logging.info(f"Fecha fin del FRONT: {response['fecha_fin']}")
        job_id_cierre = create_cron_job(response["fecha_fin"], response["id"])
        fecha_obj = datetime.strptime(body["fecha_inicio"], "%Y-%m-%dT%H:%M")
        month_name = fecha_obj.strftime("%B")
        nombre_mes = MONTHS_MAP[month_name]
        job_id = agregar_tarea_programada_notificaciones(3, fecha_obj, nombre_mes, response["nivel_notificacion"])

        if job_id is not None and job_id_cierre is not None:
            logging.info(f"### tarea_id_apertura: {job_id} - tarea_id_cierre: {job_id_cierre} ###")
            periodo = db_manager_periods.DBPeriodsManager()
            data, status = periodo.actualiza_periodo_job_id(
                periodo=response["id"], job_id=job_id, job_id_cierre=job_id_cierre
            )
        else:
            logging.info(f"### ocurrio un error al programar tareas ###")

    return build_response(response, status_code)


@blp.route("/periodos/<period_id>", methods=["PUT"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.UPDATE, ModuleEnum.MANAGEMENT)
@audit.web_audit(seccion="administracion/periodos", method_to_filter=["GET"])
@logger_decorator
def update_period(headers, period_id):
    """
    Modifica un periodo y reprograma sus tareas
    """
    body = get_body_from_request(request)
    endpoints = periods_endpoints.PeriodsEndpoints(db_manager_periods.DBPeriodsManager)
    errors = validate_periods.ValidateModPeriods().validate(body)
    if errors:
        return build_response(errors, 400)

    periodo = db_manager_periods.DBPeriodsManager()
    flag_validacion, flag_envio, mensaje = periodo.valida_modificacion_periodo(period_id, body["fecha_inicio"])

    if flag_validacion:
        response, status_code = endpoints.put(period_id=period_id, body=body, headers=headers)
        if status_code == 200:
            tarea_eliminada_cierre = (
                eliminar_tarea_programada_notificaciones(response["tarea_id_cierre"])
                if response["tarea_id_cierre"] is not None
                else True
            )

            job_id_cierre = None
            job_id = None

            if tarea_eliminada_cierre:
                job_id_cierre = create_cron_job(response["fecha_fin"], response["id"])

            if flag_envio:
                logging.info(f"Se debe enviar notificación")
                tarea_eliminada_apertura = (
                    eliminar_tarea_programada_notificaciones(response["tarea_id_apertura"])
                    if response["tarea_id_apertura"] is not None
                    else True
                )

                if tarea_eliminada_apertura:
                    fecha_inicio = response["fecha_inicio"]
                    month_name = fecha_inicio.strftime("%B")
                    nombre_mes = MONTHS_MAP[month_name]
                    job_id = agregar_tarea_programada_notificaciones(
                        3, fecha_inicio, nombre_mes, response["nivel_notificacion"]
                    )
                    if job_id is None:
                        logging.info(f"Ocurrio error al eliminar job de envio")
            else:
                job_id = response["tarea_id_apertura"]

            logging.info(f"### job_id_apertura: {job_id} - job_id_cierre: {job_id_cierre}")
            data, status = periodo.actualiza_periodo_job_id(
                periodo=response["id"], job_id=job_id, job_id_cierre=job_id_cierre
            )
    else:
        status_code = 400
        response = {"message": mensaje}

    return build_response(response, status_code)


@blp.route("/periodos/<period_id>", methods=["DELETE"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.DELETE, ModuleEnum.MANAGEMENT)
@audit.web_audit(seccion="administracion/periodos", method_to_filter=["GET"])
@logger_decorator
def delete_period(headers, period_id):
    """
    Elimina un periodo y sus tareas programadas
    """
    endpoints = periods_endpoints.PeriodsEndpoints(db_manager_periods.DBPeriodsManager)
    periodo = db_manager_periods.DBPeriodsManager()
    data_periodo = periodo.obtiene_periodo_por_id(period_id)
    response, status_code = endpoints.delete(period_id=period_id)

    if status_code == 204:
        if data_periodo["tarea_id_cierre"] is not None:
            tarea_eliminada_cierre = eliminar_tarea_programada_notificaciones(data_periodo["tarea_id_cierre"])

        if data_periodo["tarea_id_apertura"] is not None:
            tarea_eliminada_apertura = eliminar_tarea_programada_notificaciones(data_periodo["tarea_id_apertura"])

    return build_response(response, status_code)


@blp.route("/periodos/<period_id>/oaes", methods=["PATCH"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.VALIDATE_SEND, (ModuleEnum.HOME, ModuleEnum.MANAGEMENT))
@audit.web_audit(seccion="administracion/periodos", method_to_filter=["GET"])
@logger_decorator
def update_period_oaes(headers, period_id):
    """
    Envía, aprueba o rechaza el periodo de una institución
    """
    raw_body = get_body_from_request(request)
    try:
        body = validate_periods.ValidateModOAEPeriods().load(raw_body)
    except ValidationError as err:
        return build_response(err.messages, 400)

    error_permisos = validate_periods.validar_modificacion_periodo_oae(
        oae_id_body=body["oae_id"],
        perfil_header=headers.get("perfil"),
        oae_header=headers.get("oae"),
    )
    if error_permisos:
        return build_response(*error_permisos)

    endpoints = periods_endpoints.PeriodsEndpoints(db_manager_periods.DBPeriodsManager)
    response, status_code = endpoints.patch(period_id=period_id, body=body, headers=headers)
    if status_code == 200:
        notification_handler(body=body, endpoints=endpoints)

    return build_response(response, status_code)


@blp.route("/estado-periodo", methods=["GET"])
@jwt_required()
# Lo llama la cabecera (HeaderUser) desde cualquier pantalla, incluso las que no son módulo.
@check_permission(PermissionEnum.READ_ALL, tuple(ModuleEnum), fallback_module=ModuleEnum.HOME)
@logger_decorator
def period_status():
    """
    Funcion que se encarga de devolver si hay un periodo abierto o no
    """
    errors = validate_periods.ValidatePeriodStatus().validate(request.args)
    if errors:
        return build_response(errors, 400)
    response, status_code = obtener_estado_periodo(
        oae_id=int(request.args["oae_id"]),
        modulo=request.args["modulo"],
        rut=request.headers.get("rut"),
        headers=request.headers,
    )
    return build_response(response, status_code)


@blp.route("/estado-cumplimiento", methods=["GET"])
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.HOME)
@logger_decorator
def compliance_status():
    """
    Fase de preparación de la institución oae_id (query string): su periodo aprobado por la autoridad, si lo hay.
    Rut y Perfil del header ya los validaron el hook de app.py (rut = el del JWT) y check_permission.
    """
    errors = validate_periods.ValidateComplianceStatus().validate(request.args)
    if errors:
        return build_response(errors, 400)
    rut = (request.headers.get("Rut") or "").strip()
    perfil = (request.headers.get("Perfil") or "").strip()
    # check_permission ya los exige; si faltaran, se niega el acceso en vez de responder 500.
    if not rut or not perfil.isdigit():
        return build_response({"message": "Headers Rut y Perfil inválidos"}, 403)
    endpoints = periods_endpoints.PeriodStatusEndpoints(db_manager_periods.ComplianceStatus)
    response, status_code = endpoints.get(
        # ValidateComplianceStatus ya exige oae_id entero (400 si falta o no lo es).
        oae_id=int(request.args.get("oae_id")),
        rut=rut,
        perfil=int(perfil),
    )
    return build_response(response, status_code)


@blp.route("/carga-masiva", methods=["GET"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT)
# @logger_decorator
def get_bulk_loads(headers):
    """
    Lista las cargas masivas
    """
    endpoints = bulk_load_endpoints.BulkLoadEndpointsUsers(db_manager_bulk_load.DBBulkLoadUsers)
    response, status_code = endpoints.get()
    return build_response(response, status_code)


@blp.route("/carga-masiva/usuarios", methods=["POST"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.CREATE, ModuleEnum.MANAGEMENT)
# @logger_decorator
def bulk_load_users(headers):
    """
    Procesa la carga masiva de usuarios
    """
    endpoints = bulk_load_endpoints.BulkLoadEndpointsUsers(db_manager_bulk_load.DBBulkLoadUsers)
    errors = validate_bulk_load.ValidateBulkLoad().validate(request.json)
    if errors:
        return build_response(errors, 400)
    try:
        response, status_code = endpoints.post(body=request.json, rut=headers["rut"], oae=headers["oae"])
    except S3ObjectNotFound as e:
        return handle_s3_object_not_found(e)
    except S3ActionsException as e:
        return handle_s3_action_error(e)
    return build_response(response, status_code)


@blp.route("/carga-masiva/carga-archivo/usuarios", methods=["GET"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.CREATE, ModuleEnum.MANAGEMENT)
@logger_decorator
def load_file_users(headers):
    errors = validate_bulk_load.ValidateBulkLoad().validate(request.args)
    if errors:
        return build_response(errors, 400)
    try:
        response, status_code = get_s3_url(
            action="put_object",
            bucket_name=os.getenv("S3_UPLOAD_BUCKET"),
            prefix="cargas/usuarios",
            file_name=request.args["archivo"],
        )
    except S3ActionsException as e:
        return handle_s3_action_error(e)
    return build_response(response, status_code)


@blp.route("/carga-masiva/plantillas/usuarios", methods=["GET"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT)
@logger_decorator
def get_user_template(headers):
    try:
        response, status_code = get_s3_url(
            action="get_object",
            bucket_name=os.getenv("S3_UPLOAD_BUCKET"),
            prefix="plantillas",
            file_name="usuarios.xlsx",
        )
    except S3ActionsException as e:
        return handle_s3_action_error(e)
    return build_response(response, status_code)


@blp.route("/carga-masiva/caracterizacion", methods=["POST"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.CREATE, ModuleEnum.MANAGEMENT)
@logger_decorator
def bulk_load_pa(headers):
    errors = validate_bulk_load.ValidateBulkLoadPA().validate(request.json)
    if errors:
        return build_response(errors, 400)
    endpoints = bulk_load_endpoints.BulkLoadEndpointsPA(db_manager_bulk_load.DBBulkLoadPA)
    try:
        response, status_code = endpoints.post(body=request.json, headers=headers)
    except S3ObjectNotFound as e:
        return handle_s3_object_not_found(e)
    except S3ActionsException as e:
        return handle_s3_action_error(e)
    return build_response(response, status_code)


@blp.route("/carga-masiva/carga-archivo/caracterizacion", methods=["GET"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.CREATE, ModuleEnum.MANAGEMENT)
@logger_decorator
def load_file_pa(headers):
    errors = validate_bulk_load.ValidateBulkLoad().validate(request.args)
    if errors:
        return build_response(errors, 400)
    try:
        response, status_code = get_s3_url(
            action="put_object",
            bucket_name=os.getenv("S3_UPLOAD_BUCKET"),
            prefix="cargas/caracterizacion",
            file_name=request.args["archivo"],
        )
    except S3ActionsException as e:
        return handle_s3_action_error(e)
    return build_response(response, status_code)


@blp.route("/carga-masiva/plantillas/caracterizacion", methods=["GET"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT)
@logger_decorator
def get_pa_template(headers):
    try:
        response, status_code = get_s3_url(
            action="get_object",
            bucket_name=os.getenv("S3_UPLOAD_BUCKET"),
            prefix="plantillas",
            file_name="procedimientos_administrativos.xlsx",
        )
    except S3ActionsException as e:
        return handle_s3_action_error(e)
    return build_response(response, status_code)


@logger_decorator
def send_auto_notification(send_notification_data):
    try:
        logging.info("Enviando notificacion automatica")
        logging.info(f"Buscanto template por id: {send_notification_data['notificationId']}")
        desired_auto_notification = find_auto_notifications(id=send_notification_data["notificationId"])[0]
        if desired_auto_notification["is_active"] is False:
            return {"message": "La notificación no está activa"}, 400
        raw_body_formatted = str(desired_auto_notification["body"]).format(**send_notification_data["bodyParameters"])
        html_body = agregar_firma_correos(desired_auto_notification["body"])

        from backend.shared.entorno import es_produccion

        if not es_produccion():
            desired_auto_notification["subject"] += " - DEVEL"

        notification = Notification(
            subject=str(desired_auto_notification["subject"]).format(**send_notification_data["subjectParameters"]),
            body=str(html_body).format(**send_notification_data["bodyParameters"]),
        )
        to = [os.getenv("DEFAULT_NOTIFICATION_EMAIL")]
        recipients = send_notification_data["recipients"]
        if send_notification_data["notificationId"] in [1, 2]:
            # Se solicita enviar como 'to' a los receptores de las notificaciones
            # con id 1 y 2
            to = send_notification_data["recipients"]
            recipients = []
        # Notification service
        notification_service = DGDEmailNotificationService(notification_encryptor=Base64NotificationEncryptor())
        notification_service.send_notification(
            to=to,
            recipients=recipients,
            notification=notification,
        )
        if has_request_context():
            g.data["body"] = strip_html(raw_body_formatted)
        return {"message": "La notificación fue enviada con éxito!"}, 200
    except Exception as e:
        return str(e), 500


@blp.route("/proceso/periodos/<period_id>/oaes/<oae_id>", methods=["PATCH"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.UPDATE, ModuleEnum.MANAGEMENT)
@logger_decorator
def process(headers, period_id, oae_id):
    if headers["perfil"] != 1:
        return build_response({"message": "perfil inválido para ejecutar la acción"}, 401)

    if not period_id or not oae_id:
        return build_response({"message": "oae_id o period_id no son válidos"}, 422)

    endpoints = process_periods_institutions_endpoint.ProcessEndpoints(db_manager_process.DBProcessManager)
    response, status_code = endpoints.patch(period_id=period_id, oae_id=oae_id)
    return build_response(response, status_code)


@blp.route("/tareas-programadas/tareas/historico", methods=["POST"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.CREATE, ModuleEnum.MANAGEMENT)
@logger_decorator
def crea_task_historico(headers):
    if headers["perfil"] != 1:
        return build_response({"message": "perfil inválido para ejecutar la acción"}, 401)

    job_id = ejecucion_primera_vez_historico()
    mensaje = f"Tarea ejecutada correctamente - id: {job_id}" if job_id else "Tarea con errores"
    return {"message": mensaje}, 200


@blp.route("/tareas-programadas/tareas/nocturna", methods=["POST"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.CREATE, ModuleEnum.MANAGEMENT)
@logger_decorator
def crea_task_nocturna(headers):
    if headers["perfil"] != 1:
        return build_response({"message": "perfil inválido para ejecutar la acción"}, 401)

    job_id = programar_tarea_nocturna()
    mensaje = f"Tarea nocturna programada correctamente - id: {job_id}" if job_id else "Tarea con errores"
    return {"message": mensaje}, 200


@blp.route("/tareas-programadas/tareas/nocturna/estado", methods=["GET"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT)
@logger_decorator
def verificar_existencia_tarea_nocturna(headers):
    try:
        return jsonify({"existe_tarea": existe_tarea_nocturna() is not None}), 200
    except Exception as e:
        logging.exception(f"Error: {e}")
        return jsonify({"existe_tarea": False}), 500


@blp.route("/tareas-programadas/tareas", methods=["GET"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT)
@logger_decorator
def obtener_detalle_tareas_programadas(headers):
    tareas = mostrar_tareas_programadas()
    return jsonify(tareas), 200


@blp.route("/tareas-programadas/tareas/<id_tarea>", methods=["DELETE"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.DELETE, ModuleEnum.MANAGEMENT)
@logger_decorator
def eliminar_tarea_programada_por_id(headers, id_tarea=None):
    if id_tarea:
        tareas = borrar_tarea_programada_por_id(id_tarea)
        status = tareas.pop("status")
        return jsonify(tareas), status
    else:
        return jsonify({"message": "Falta id para eliminar tarea", "id": None}), 422


@blp.route("/tareas-programadas/tareas/historico/estado", methods=["GET"])
@use_args(security_validations.SecurityValidations(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT)
@logger_decorator
def verificar_existencia_tareas_programadas_historico(headers):
    existe, status = obtener_estado_tarea_programada_historico()
    return jsonify({"existe_tarea": existe}), status


@blp.route("/preguntas", methods=["GET"])
@use_args(security_validations.SecurityValidations(), location="headers")
@logger_decorator
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT)
def get_preguntas(headers):
    """
    Obtener preguntas
    """
    if headers["perfil"] != 1:
        return build_response({"message": "perfil inválido para ejecutar la acción"}, 401)

    endpoints = questions_endpoints.QuestionsEndpoints(db_manager_questions.DBQuestionsManager)
    response, status_code = endpoints.get()
    return build_response(response, status_code)


@blp.route("/preguntas/<int:id>", methods=["GET"])
@use_args(security_validations.SecurityValidations(), location="headers")
@logger_decorator
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT)
def get_preguntas_by_id(headers, id=None):
    """
    Obtener preguntas por id
    """
    if headers["perfil"] != 1:
        return build_response({"message": "perfil inválido para ejecutar la acción"}, 401)

    endpoints = questions_endpoints.QuestionsEndpoints(db_manager_questions.DBQuestionsManager)
    response, status_code = endpoints.get(id=id)
    return build_response(response, status_code)


@blp.route("/preguntas/<int:id>", methods=["PUT"])
@use_args(security_validations.SecurityValidations(), location="headers")
@use_args(validate_questions.ValidateQuestion(), location="json")
@logger_decorator
@jwt_required()
@check_permission(PermissionEnum.UPDATE, ModuleEnum.MANAGEMENT)
def update_preguntas_by_id(headers, body, id=None):
    """
    Actualiza preguntas por id
    """
    if headers["perfil"] != 1:
        return build_response({"message": "perfil inválido para ejecutar la acción"}, 401)

    endpoints = questions_endpoints.QuestionsEndpoints(db_manager_questions.DBQuestionsManager)
    response, status_code = endpoints.put(id_pregunta=id, body=body)

    # Se audita solo si la pregunta se actualizó. Directo (sin la cola) para que el registro no se pierda
    # si el worker de auditoría no está corriendo.
    if status_code == 200:
        record = audit._create_record(
            request,
            seccion="administracion/preguntas",
            request_method="PUT",
            data_detalle={**g.data, "id_record": id},
        )
        try:
            Auditoria().save_audit_register(record)
        except Exception:
            # La pregunta ya quedó guardada: no se responde error al usuario, pero queda en el log.
            logger.exception(f"No se pudo registrar la auditoría de la pregunta {id}: {record}")

    return build_response(response, status_code)
