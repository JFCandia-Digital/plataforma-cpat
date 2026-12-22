import os
from flask import redirect, request
from flask_smorest import Blueprint, abort
from flask_jwt_extended import create_access_token, create_refresh_token
from flask import Flask, request, make_response, jsonify, g
from webargs.flaskparser import use_args, parser
import json
import pytz
from rq import Queue
from rq.job import Job
from rq.exceptions import NoSuchJobError
from werkzeug.exceptions import HTTPException, UnprocessableEntity
from waitress import serve  # Used in prod.
from backend.shared.auditoria_service.collector import AuditContext
from flask_talisman import Talisman
import re
import pytz

# Estructuras de datos de entrada y salida
from backend.modules.caracterizacion.models.forms import (
    SecurityHeaders,
    FormularioPA,
    FormularioPreguntas,
    ValidateQueryStringAPINotificador,
    ValidateQueryStringIdAPINotificador,
    ValidateApiKeyNotificador,
)
from backend.modules.caracterizacion.bussines.formulario import (
    create_procedimiento,
    read_procedimiento,
    remove_procedimiento,
    get_preguntas,
    get_all_respuestas,
    save_respuestas,
    update_procedimiento_tipo_registro,
    NotFoundDataException,
    ProcessClosedException,
    NotAdminError,
    change_pa_status_procedimiento,
    consulta_notificaciones,
    consulta_notificaciones_,
    chequear_periodo_institucion,
    verificar_existencia_pa,
    obtener_institucionid_por_pa,
    institucion_de_pa,
    puede_eliminar_pa,
    puede_ver_pa,
    puede_editar_pa,
    info_institucion,
    crear_codigo_codificador,
    avisar_codificador,
    pa_type_is_editable,
    get_nombre_modificacion_pa,
)
from backend.modules.caracterizacion.actions.backup_pa import create_backup
from backend.modules.caracterizacion.utils.code_generator import procesar_preguntas
from backend.modules.caracterizacion.utils.manage_period_id_redis import save_period_id_redis, get_period_id_redis
from backend.modules.administracion.utils.list_cache import table_get, bust_tables
from backend.modules.caracterizacion.actions.certificates import (
    get_certificados,
    get_procedimientos,
    get_instituciones_organismo,
)
from backend.modules.caracterizacion.actions.periodos_service import fetch_preguntas_habilitadas

from datetime import datetime
from backend.modules.caracterizacion.utils.exceptions import IncompatibleData, IntegrityException
from marshmallow.exceptions import ValidationError
from marshmallow import fields
from backend.modules.caracterizacion.bussines.instituciones import (
    get_instituciones_code_and_name,
    get_pas_filter,
    carga_ctd_data,
)
from backend.modules.caracterizacion.bussines.procedimientos_integracion import actualiza_procedimientos_integraciones
from backend.modules.administracion.scripts.code_generator import actualizar_codigos_decodificador
from backend.shared.redis_client import get_redis
from flask_jwt_extended import jwt_required
from backend.shared.jwt_connector.connector import verificar_token_en_before_request
from backend.shared.check_permission import check_permission
from backend.shared.constantes import PermissionEnum, ModuleEnum
import logging
from backend.modules.auditoria.utils.detail_builder import _build_caracterizacion_status_detail

logger = logging.getLogger(__name__)
audit = AuditContext(queue_name=os.getenv("QUEUE_NAME_AUDIT", "auditoria"))

blp = Blueprint("Caracterizacion", __name__, description="Operaciones de reporte")

conn = get_redis(decode_responses=False)
queue = Queue(os.getenv("QUEUE_NAME", "rnt_integracion"), connection=conn)


def _encolar_aviso_codificador(pa_id, eliminar=False):
    # Guardar o eliminar un PA no espera al codificador: el aviso va por RQ. Sin Redis se avisa en línea,
    # acotado por el timeout del cliente del codificador.
    try:
        queue.enqueue(avisar_codificador, pa_id, eliminar=eliminar, job_timeout=60)
    except Exception as e:
        logger.warning(f"No se pudo encolar el aviso al codificador: {e!r}; se envía en línea")
        avisar_codificador(pa_id, eliminar=eliminar)


TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
TIME_ZONE = os.getenv("TIME_ZONE", "Chile/Continental")
REGISTRO_NO_EXISTE = "No existe el registro."
santiagoTz = pytz.timezone(TIME_ZONE)

rutas_sn_validacion_tkn = [
    "/caracterizacion/procedimientos/codigo/notificador",
    "/caracterizacion/procedimientos/id/notificador",
]


@blp.route("/")
def get():
    message = "Hello World, Caracterizacion"
    return message, 200


@blp.errorhandler(Exception)
def error_servicio(e):
    from backend.shared.error_handler.http_errors import http_for_uncaught

    mapped = http_for_uncaught(e)
    if mapped:
        return mapped
    logging.exception("Error interno del servicio ")
    return str(e), 500


@blp.errorhandler(IntegrityException)
def integrity_handler(e):
    logger.error(str(e))
    return f"Error de integridad: {str(e)}", 409


@blp.errorhandler(IncompatibleData)
def bad_request(e):
    return {"message": f"Error de datos {str(e)}"}, 400


@blp.errorhandler(NotAdminError)
def not_admin(e):
    logger.debug(f"ERROR 403: {str(e)}")
    return {"message": "El usuario no tiene permisos para realizar esta acción"}, 403


@blp.errorhandler(NotFoundDataException)
def not_found(e):
    return {"message": str(e)}, 404


@blp.errorhandler(UnprocessableEntity)
def error_datos(e):
    logger.debug("ERROR: UnprecessableEntity")
    return {"message": str(e)}, 422


@blp.errorhandler(ValidationError)
def error_datos2(e):
    return {"message": str(e)}, 422


@blp.errorhandler(ProcessClosedException)
def closed_period(e):
    return {"message": str(e)}, 503


@blp.errorhandler(HTTPException)
def handle_exception(e):
    """Return JSON instead of HTML for HTTP errors."""
    # start with the correct headers and status code from the error
    response = e.get_response()
    # replace the body with JSON
    response.data = json.dumps(
        {
            "code": e.code,
            "name": e.name,
            "description": e.description,
        }
    )
    response.content_type = "application/json"
    return response


@parser.error_handler
def handle_request_parsing_error(err, req, schema, *, error_status_code, error_headers):
    """
    Este handler procesa errores especificos del parser Flask/Marshmellow
    """
    logger.error("Error en el parser.")
    logger.error(err)
    logger.error(schema.dumps)
    logger.error(error_status_code)
    logger.error(req)
    logger.error(req.path)
    logger.error(error_headers)
    raise UnprocessableEntity(err)


@parser.location_loader("array_object")
def load_data(request, schema):
    """
    CUSTOM PARSERS: este parser proceso array de objetos del tipo :
    [{'nombre': 'a'}, {'nombre': '2'}]. Cada objeto es transformado al
    objeto marshmallow que coorespoda. Se debe declarar el objeto en
    use_args como many=True
    ej:
    ```
    @app.route('/test',methods=['POST'])
    @use_args(FormularioPreguntas(many=True),location="array_object")
    def test(item):
        logger.debug(item)
        return "ok",200
    ```
    """
    try:
        # logger.debug(schema)
        nschema = schema.loads(request.data)
        # logger.debug(nschema)
        return nschema
    except ValidationError:
        logger.debug("Error en parser")
        raise


###################

### Before request

###################


@blp.before_request
def before_request_func():
    """
    Used for saving the Period ID in the Audit module.

    Gets the current period ID from the Redis cache. If it is not found,
    it gets it from the Admin Module. Then it saves it in the Redis cache.
    Finally, it sets the Period ID in the app context for the Audit module.

    """
    # validacion del token para que no genere error cuando expira
    error_response = None if request.path in rutas_sn_validacion_tkn else verificar_token_en_before_request()
    if error_response:
        # evitamos el error 500
        return error_response
    # logger.info("before_request_func start")
    current_cpat_period_redis = get_period_id_redis()
    if current_cpat_period_redis:
        # logger.info("before_request_func IF")
        g.data = {"current_cpat_period": current_cpat_period_redis}
    else:
        # logger.info("before_request_func ELSE")
        oae_request = request.headers.get("oae")
        current_cpat_period = fetch_preguntas_habilitadas(oae_request)
        current_cpat_period_id = current_cpat_period.get("periodo_id", 0)
        save_period_id_redis(current_cpat_period_id)
        # If period = 0, transform to None to send it to Audit
        current_cpat_period_id = None if current_cpat_period_id == 0 else current_cpat_period_id
        # logger.info(f"Periodo enviado a audit: {current_cpat_period_id}")
        g.data = {"current_cpat_period": current_cpat_period_redis}

    # Extract pa_id from the URL for '/caracterizacion/<int:oae_id>/<string:pa_id>' endpoint.
    pa_id = request.view_args.get("pa_id")
    if pa_id:
        g.data["id_record"] = pa_id

    # logger.info("before_request_func end")


#############################################

### SECCIÓN SERVICIOS DE CARACTERIZACION (PA)

#############################################


@blp.route("/caracterizacion", methods=["GET"], defaults={"oae_id": None, "ca_id": None})
@blp.route("/caracterizacion/<int:oae_id>", methods=["GET"], defaults={"ca_id": None})
@blp.route("/caracterizacion/<int:oae_id>/<string:ca_id>", methods=["GET"])
@use_args(SecurityHeaders(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.RECORDS)
def list_all_forms(headers, oae_id, ca_id):
    perfil = headers.get("perfil")
    oae_header = headers.get("oae")

    if not oae_id:
        if oae_id == 0 or perfil != 1:
            return make_response(jsonify({"error": "No tienes permisos para ver estos registros."}), 403)
    else:
        inst = institucion_de_pa(int(ca_id)) if (ca_id and ca_id.isdigit()) else info_institucion(oae_id)
        if not inst or (ca_id and inst["id_institucion"] != oae_id):
            return make_response(jsonify({"error": "No existe el registro o la institución."}), 404)
        if not puede_ver_pa(perfil, oae_header, inst):
            return make_response(jsonify({"error": "No tienes permisos para ver registros de esta institución."}), 403)

    result = read_procedimiento(oae_id=oae_id, id_procedimiento=ca_id, perfil_id=perfil)
    return (jsonify({"items": result}), 200) if result else ([], 204)


@blp.route("/caracterizacion/<int:oae_id>", methods=["POST"])
@use_args(FormularioPA(), location="json")
@use_args(SecurityHeaders(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.CREATE, ModuleEnum.RECORDS)
@audit.web_audit(seccion="caracterizacion/registro", audit_after=True)
def create_crear_form(data, headers, oae_id):
    """
    Crea un procedimiento de tipo PA, PT o TR. Solo crea el procedimiento
    este no crea las preguntas o el formulario.
    """
    # logger.info(f'Creando Caracterización con ID de institución ${oae_id}')

    perfil_id = headers.get("perfil")
    if not puede_editar_pa(perfil_id, headers.get("oae"), oae_id):
        return make_response(jsonify({"error": "Solo puedes crear registros en tu institución."}), 403)

    data.update({"id_institucion": oae_id})
    data.update({"fecha_creacion": datetime.now(santiagoTz).strftime(TIME_FORMAT)})
    data.update({"fecha_actualizacion": datetime.now(santiagoTz).strftime(TIME_FORMAT)})

    # logger.info("Datos del formulario actualizados: %s", data)

    check_envio = chequear_periodo_institucion(perfil_id=perfil_id, oae_id=oae_id)
    # logger.info("chequear_periodo_institucion: %s", check_envio)

    # # Prohibición (temporal) de crear registros para diciembre
    # return make_response(jsonify({ "message" : "No es posible crear registro." }), 409)
    # Se verifica si la institución cerró el periodo
    if check_envio == 404:
        # logger.info("Caso 404 la institución cerró")
        return make_response(
            jsonify({"message": "La institución ha cerrado el periodo, no puede seguir editando."}), 409
        )
    elif check_envio == 409:
        # logger.info("Caso 409 el periodo cerró")
        return make_response(
            jsonify({"message": "El periodo de actualización ha cerrado, no puede seguir editando."}), 409
        )
    elif check_envio == 500:
        # logger.info("Caso 500 error de la función")
        return make_response(jsonify({"message": "Ocurrió un error al crear el registro. Intente nuevamente."}), 409)

    verificacion_pa = verificar_existencia_pa(data["nombre_proceso_administrativo"], oae_id)
    if verificacion_pa is not None:
        if verificacion_pa > 0:
            return make_response(jsonify({"message": "Ya existe un procedimiento con el nombre ingresado"}), 409)
        elif verificacion_pa == 0:
            id_record = create_procedimiento(procedimiento=data, perfil_id=perfil_id)
            # logging.info(f'Hasta aqui todod bien: {id_record}')
            if id_record:
                crear_codigo_codificador(id_record)
            return make_response(jsonify({"id": id_record}), 200)
    else:
        return make_response(jsonify({"message": "Ha ocurrido un error en verificación pa"}), 500)


@blp.route("/caracterizacion/<int:oae_id>/<string:pa_id>", methods=["DELETE"])
@use_args(SecurityHeaders(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.DELETE, ModuleEnum.RECORDS)
@audit.web_audit(seccion="caracterizacion/registro")
def listone_delete_update(headers, oae_id, pa_id):
    """
    Cambia el estado de un PA a Eliminado.
    """
    institucion = institucion_de_pa(int(pa_id)) if pa_id.isdigit() else None
    if institucion is None:
        return make_response(jsonify({"error": REGISTRO_NO_EXISTE}), 404)
    if not puede_eliminar_pa(headers["perfil"], headers["oae"], oae_id, institucion):
        return make_response(jsonify({"error": "Solo puedes eliminar registros de tu institución."}), 403)
    error, codigo = remove_procedimiento(
        id_procedimiento=pa_id,
        fecha_actualizacion=datetime.now(santiagoTz).strftime(TIME_FORMAT),
        rut=headers["rut"],
        oae_id=oae_id,
        perfil_id=headers["perfil"],
        oae_pa=institucion["id_institucion"],
    )
    if not error:
        _encolar_aviso_codificador(pa_id, eliminar=True)
    return jsonify({"error": error, "codigo_procedimiento": codigo, "status": 200})


@blp.route("/caracterizacion/<int:oae_id>/<string:pa_id>", methods=["PATCH"])
@use_args(FormularioPA(), location="json")
@use_args(SecurityHeaders(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.UPDATE, ModuleEnum.RECORDS)
@audit.web_audit(seccion="caracterizacion/registro-tipo")
def pa_type_patch(data, headers, oae_id, pa_id):
    institucion = institucion_de_pa(int(pa_id)) if pa_id.isdigit() else None
    if institucion is None:
        return make_response(jsonify({"error": REGISTRO_NO_EXISTE}), 404)
    if not puede_editar_pa(headers["perfil"], headers["oae"], oae_id) or not puede_editar_pa(
        headers["perfil"], headers["oae"], institucion["id_institucion"]
    ):
        return make_response(jsonify({"error": "Solo puedes modificar registros de tu institución."}), 403)

    if not pa_type_is_editable(
        status_pa=institucion["estado"],
        cod_pa=institucion["codigo_procedimiento"],
        oae=institucion["id_institucion"],
        perfil_id=headers["perfil"],
    ):
        return make_response(jsonify({"error": "El tipo de registro no es editable."}), 403)

    check_envio = chequear_periodo_institucion(perfil_id=headers["perfil"], oae_id=institucion["id_institucion"])
    # Se verifica si la institución cerró el periodo
    if check_envio == 404:
        return make_response(
            jsonify({"message": "La institución ha cerrado el periodo, no puede seguir editando"}), 409
        )
    elif check_envio == 409:
        return make_response(
            jsonify({"message": "El periodo de actualización ha cerrado, no puede seguir editando"}), 409
        )
    elif check_envio == 500:
        return make_response(jsonify({"message": "Ocurrió un error al crear el registro. Intente nuevamente"}), 409)

    tipo_procedimiento = data.get("tipo_procedimiento")
    update_procedimiento_tipo_registro(id_procedimiento=pa_id, tipo_registro=tipo_procedimiento)
    return make_response(jsonify({"message": "Se actualizó el tipo de registro correctamente"}), 200)


@blp.route("/caracterizacion/change_pa_status", methods=["PUT"])
@use_args(SecurityHeaders(), location="headers")
@use_args({"pa_id": fields.Integer(required=True)}, location="json")
@jwt_required()
@check_permission(PermissionEnum.UPDATE, ModuleEnum.RECORDS)
@audit.web_audit(
    seccion="caracterizacion/registro-estado",
    check_http_codes_per_path={"path": "/caracterizacion/change_pa_status", "http_codes": [200]},
    audit_after=True,
)
def change_pa_status(headers, args):
    """
    Cambia el estado de un PA de Eliminado a Pendiente (restaurar).
    El Administrador restaura en cualquier institución; el resto, solo PAs de su institución (header oae).
    """
    pa_id = args.get("pa_id")
    institucion = institucion_de_pa(pa_id)
    if institucion is None:
        return make_response(jsonify({"error": REGISTRO_NO_EXISTE}), 404)
    if not puede_editar_pa(headers.get("perfil"), headers.get("oae"), institucion["id_institucion"]):
        return make_response(jsonify({"error": "Solo puedes restaurar registros de tu institución."}), 403)
    if institucion["estado"] != "Eliminado":
        return make_response(jsonify({"error": "Solo se pueden restaurar registros eliminados."}), 409)

    result = change_pa_status_procedimiento(
        id_procedimiento=pa_id,
        perfil_id=headers.get("perfil"),
        rut=headers.get("rut"),
        oae_id=institucion["id_institucion"],
    )
    g.data["id_record"] = str(pa_id)
    g.data.update(_build_caracterizacion_status_detail(pa_id))
    return make_response(jsonify({"message": result}), 200)


@blp.route("/caracterizacion/filtro-pa", methods=["GET"])
@use_args(SecurityHeaders(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, (ModuleEnum.RECORDS, ModuleEnum.HOME, ModuleEnum.STATISTICS))
def list_pas_filter(headers):
    """
    Retorna una lista de OAEs, filtrando los ministerios.
    """
    # logger.info('Ingresando a /caracterizacion/filtro-pa')

    perfil_id = headers["perfil"]
    rut = headers["rut"]
    oae = headers["oae"]
    oaes_dict = get_pas_filter(perfil_id=perfil_id, rut=rut, oae_id=oae)

    if oaes_dict == {}:
        # logger.info('No se encontraron OAEs en filtro-pa')
        return {"message": "No se encontraron OAEs"}, 204
    # logger.info('Retornando datos de filtro-pa')
    return [{"key": k, "value": v} for k, v in oaes_dict.items()], 200


@blp.route("/integracion/data/<service>", methods=["GET"])
@use_args(SecurityHeaders(), location="headers")
@use_args({"id_inst": fields.Int(), "seleccion": fields.String(load_default=None)}, location="query")
@use_args({"institucion_code": fields.String(required=False, load_default=None)}, location="query")
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.RECORDS)
def integration_data_services(headers, qry_str, institucion_code, service):
    """
    El front manda id_inst para la pregunta actual y como respuesta seleccionada

    param qry_string: contine el id numerico de la OAE y la seleccion para la pregunta con ID 95
    """
    # logger.info(f"Procesando servicio: {service}")

    service = service.lower()
    if service == "instituciones":  # TODO: mostrar igual a este
        instituciones = get_instituciones_code_and_name(oae_id=headers["oae"])
        # return [ { "key": k, "value": v } for k,v in instituciones.items() ], 200
        # modificación sprint1 se agregan items no registrados
        data_instituciones = [{"key": k, "value": v} for k, v in instituciones.items()]
        if len(data_instituciones) > 0:
            data_instituciones.append({"key": "PJ-CBR-NNNNN", "value": "Conservador de Bienes Raíces"})
            data_instituciones.append({"key": "PE-MUN-NNNNN", "value": "Municipios"})
        return data_instituciones, 200

    elif service == "certificados":  # TODO: sigue para los siguientes pasos del flujo
        code_institucion = institucion_code.get("institucion_code")
        certificados = get_certificados(code_institucion)
        return [{"key": k, "value": v} for k, v in certificados.items()], 200

    elif service == "procedimientos":
        # toma el resultado de 'instituciones'
        id_institucion = qry_str.get("id_inst")
        institucion_code = institucion_code.get("institucion_code")
        seleccion = qry_str.get("seleccion")
        # logger.info(f"Se recibio id_institucion? {bool(id_institucion)}")
        # logger.info(f"Se recibio seleccion? {bool(seleccion)}")
        # logger.info(f"Se recibio institucion_code? {bool(institucion_code)}")

        procedimientos = get_procedimientos(
            id_institucion=id_institucion, id_procedimiento_actual=seleccion, institucion_code=institucion_code
        )
        return [{"key": k, "value": v} for k, v in procedimientos.items()], 200

    elif service == "servicios":
        seleccion = qry_str["seleccion"] if "seleccion" in qry_str else None
        result_list = get_instituciones_organismo(qry_str["id_inst"], seleccion)
        return result_list

    return {"message": f"Path '{service}' no existe"}, 404


#######################

### Seccion formularios

#######################


@blp.route("/caracterizacion/formulario/pregunta", defaults={"cod_pa": None}, methods=["GET"])
@blp.route("/caracterizacion/formulario/pregunta/<cod_pa>", methods=["GET"])
@use_args(SecurityHeaders(), location="headers")
@use_args({"oae_id_admin": fields.Int(load_default=None, required=False)}, location="query")
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, (ModuleEnum.RECORDS, ModuleEnum.MANAGEMENT))
def get_pregunta_by_pa(headers_args, args, cod_pa):
    """
    Servicio que retorna las preguntas para el formulario de un PA.

    cod_pa: Codigo de procedimiento
    oae_is_admin: Codigo de la OAE que usa el admin para acceder a
    las preguntas de la OAE que seleccione
    """
    # logger.info(f"Procesando servicio 'formulario/pregunta/{cod_pa}")

    # log args
    # logger.info(f"Args: {args}")

    oae_id_admin = args.get("oae_id_admin")

    final_oae_id = oae_id_admin if oae_id_admin else headers_args["oae"]
    # logger.info(f"OAE final: {final_oae_id}")

    preguntas = get_preguntas(
        oae_id=final_oae_id,  # TODO: implementar cambio error Admin
        pa_id=cod_pa,
        perfil_id=headers_args["perfil"],
    )
    result = None
    result = procesar_preguntas(preguntas)

    if not result:
        return jsonify([])

    return result, 200


def _header_int(nombre):
    # Igual que en app.py (no se importa de ahí: app.py importa este módulo)
    valor = (request.headers.get(nombre) or "").strip()
    return int(valor) if valor.isdigit() else None


@blp.route("/caracterizacion/formulario/respuesta/<pa_id>", methods=["GET"])
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.RECORDS)
def handle_respuestas_get(pa_id):
    """ "
    Obtener todas las respuestas por tipo de caracterización
    """
    try:
        try:
            pa = int(pa_id)
        except ValueError:
            return [], 404
        institucion = institucion_de_pa(pa)
        if institucion is None:
            return [], 404
        if not puede_ver_pa(_header_int("perfil"), _header_int("oae"), institucion):
            return make_response(jsonify({"error": "No tienes acceso a los registros de esa institución."}), 403)
        if request.method == "GET":
            result = get_all_respuestas(id_procedimiento=pa_id)
            if result:
                nombre_mod = get_nombre_modificacion_pa(pa)
                for item in result:
                    item["usuario_modificacion"] = nombre_mod
                return jsonify(result), 200
            else:
                return [], 404
    except Exception as e:
        # Si hay un error, devuelve un error 500
        return make_response(jsonify({"error": str(e)}), 500)


@blp.route("/caracterizacion/formulario/respuesta/<pa_id>", methods=["PUT"])
@use_args(FormularioPreguntas(many=True), location="array_object")
@use_args(SecurityHeaders(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.UPDATE, ModuleEnum.RECORDS)
@audit.web_audit(seccion="caracterizacion/registro")
def handle_respuestas_put(formulario, headers, pa_id):
    """
        Actualizar los valores de la alternativa:
    - Primer elemento de la lista de alterantivas va is_alternativa
    - So lista vacia entonces establecer en 0
    - Si la metadata no existe poner en cer
    """
    # logger.info(f'Procesando [PUT] /caracterizacion/formulario/respuesta/{pa_id}')
    # logger.info(f'Formulario recibido endpoint: {formulario}')
    try:
        int(pa_id)  # solo valida que el identificador sea numérico
    except (TypeError, ValueError):
        return make_response(jsonify({"message": "El identificador del procedimiento debe ser numérico"}), 400)

    flag_nombre = False
    institucion_id = obtener_institucionid_por_pa(pa_id)
    if institucion_id is None:
        return make_response(jsonify({"message": "El procedimiento administrativo no existe"}), 404)

    perfil_header = int(headers["perfil"]) if headers.get("perfil") is not None else None
    oae_header = int(headers["oae"]) if headers.get("oae") is not None else None
    rut = int(headers["rut"]) if headers["rut"] else None
    if not puede_editar_pa(perfil_header, oae_header, institucion_id):
        return make_response(
            jsonify({"message": "No tienes permisos para modificar procedimientos de otra institución"}), 403
        )

    for item in formulario:
        if item.get("id_pregunta", 0) == 2:
            # logger.info(f"pregunta 2 encontrada")
            nombre_pregunta = item["metadata"]["texto_libre"]
            flag_nombre = True
            break

    check_envio = chequear_periodo_institucion(perfil_id=headers["perfil"], oae_id=institucion_id)
    # logger.info("chequear_periodo_institucion: %s", check_envio)

    # Se verifica si la institución cerró el periodo
    if check_envio == 404:
        # logger.info("Caso 404 la institución cerró")
        return make_response(
            jsonify({"message": "La institución ha cerrado el periodo, no puede seguir editando"}), 409
        )
    elif check_envio == 409:
        # logger.info("Caso 409 el periodo cerró")
        return make_response(
            jsonify({"message": "El periodo de actualización ha cerrado, no puede seguir editando"}), 409
        )
    elif check_envio == 500:
        # logger.info("Caso 500 error de la función")
        return make_response(jsonify({"message": "Ocurrió un error al crear el registro. Intente nuevamente"}), 409)

    if flag_nombre:
        verificacion_pa = verificar_existencia_pa(nombre_pregunta, institucion_id, pa_id)
        if verificacion_pa is not None:
            if verificacion_pa > 0:
                return make_response(jsonify({"message": "Ya existe un procedimiento con el nombre ingresado"}), 409)
            elif verificacion_pa == 0:
                result = save_respuestas(
                    formulario=formulario,
                    id_procedimiento=pa_id,
                    rut=rut,
                    perfil_id=headers["perfil"],
                    oae_id=institucion_id,
                )
                g.data["id_record"] = str(pa_id)

                # save_respuestas devuelve {"error": ...} en vez de lanzar.
                rsp = "No se han podido guardar las respuestas" + str(result)
                if not result or "error" in result:
                    return make_response(jsonify({"message": rsp}), 500)

                _encolar_aviso_codificador(pa_id)
                return make_response(
                    jsonify(
                        {
                            "message": "Respuestas guardadas correctamente",
                            "fecha_actualizacion": result.get("fecha_actualizacion"),
                        }
                    ),
                    200,
                )
        else:
            return make_response(jsonify({"message": "Ha ocurrido un error en verificación pa"}), 500)
    else:
        return make_response(jsonify({"message": "El nombre del registro es obligatorio"}), 409)


###############################

### Operaciones administrativas

###############################


@blp.route("/caracterizacion/create-backup", methods=["POST"])
@jwt_required()
@check_permission(PermissionEnum.CREATE, ModuleEnum.MANAGEMENT)
def handle_create_backup():
    try:
        # Usa la función create_backup para crear el backup
        result = create_backup()
        if result:
            return jsonify(result), 200
        else:
            return jsonify({"error": "No se pudo crear el backup"}), 404
    except Exception as e:
        # Si hay un error, devuelve un error 500
        return make_response(jsonify({"error": str(e)}), 500)


@blp.route("/caracterizacion/procedimientos/codigo/notificador", methods=["GET"])
@use_args(ValidateQueryStringAPINotificador(), location="query")
@use_args(ValidateApiKeyNotificador(), location="headers")
def handle_api_notificador(params, headers):
    """API que retorna las notificaciones asociadas a los procedimientos de una instititución"""

    logging.info(params)
    codigo_institucion = params["codigo_institucion"]
    # resultado, flag = consulta_notificaciones(codigo_institucion, "codigo")
    resultado, flag = consulta_notificaciones_(codigo_institucion, "codigo_oae")
    if flag == 0:
        return jsonify({"message": resultado}), 404
    return resultado


@blp.route("/caracterizacion/procedimientos/id/notificador", methods=["GET"])
@use_args(ValidateQueryStringIdAPINotificador(), location="query")
@use_args(ValidateApiKeyNotificador(), location="headers")
def obtener_notificaciones_pa_id(params, headers):
    """API que retorna las notificaciones asociadas a los procedimientos de una instititución por id"""

    logging.info(params)
    id_institucion = params["id"]
    resultado, flag = consulta_notificaciones_(id_institucion, "id")
    if flag == 0:
        return jsonify({"message": resultado}), 404
    return resultado


"""
def create_app():

    #Esta función se usa solo para entorno productivo. No eliminar por que
    #es llamada por el servicio waitress.

    return app
"""


@blp.route("/superset", methods=["POST"])
@use_args(SecurityHeaders(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.CREATE, ModuleEnum.MANAGEMENT)
def integracion_ctd(headers):
    """Genera un job asincrono para cargar de data instituciones obtenida en ctd"""

    rut = headers["rut"]
    # respuesta = carga_ctd_data(rut)
    tarea = queue.enqueue(
        carga_ctd_data,
        rut,
        job_timeout=os.getenv("JOB_TIME_OUT", 1800),
        result_ttl=os.environ.get("JOB_TTL_TIME", 5000),
    )
    # logger.info(tarea.id)
    return {"tarea_id": tarea.id}, 202


@blp.route("/superset/<tarea_id>/status", methods=["GET"])
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT)
def integracion_ctd_estatus(tarea_id):
    """Job para integracion ctd"""
    try:
        job = Job.fetch(tarea_id, connection=conn)
        status = job.get_status(refresh=True)

        if status is not None:
            if status == "failed":
                return {"estado": "Error", "avance": job.meta, "resultado": {}}, 502
            elif status == "finished":
                # logger.info(job)
                return {"estado": "Finalizado", "avance": 100, "resultado": job.result}, 200
            else:
                avance = 0 if job.meta == {} else job.meta["avance"]
                return {"estado": "Executando", "avance": avance, "resultado": {}}, 200

        return {"estado": "No disponible"}, 503
    except NoSuchJobError:
        return {"estado": f"Error: {tarea_id} no se encuentra registrada.", "avance": 0, "resultado": {}}, 404


@blp.route("/actualizacion-codigos", methods=["POST"])
@use_args(SecurityHeaders(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.CREATE, ModuleEnum.MANAGEMENT)
def integracion_actualizacion_codigos(headers):
    """Genera un job asincrono para la actualización de códigos en decodificador"""

    # Mismo worker que la sincronización del cierre de periodo (administracion)
    tarea = Queue("administracion_process", connection=conn).enqueue(
        actualizar_codigos_decodificador,
        job_timeout=os.getenv("JOB_GESTOR_CODIGO_TIMEOUT", 3600),
        result_ttl=os.environ.get("JOB_TTL_TIME", 5000),
    )
    return {"tarea_id": tarea.id}, 202


@blp.route("/actualizacion-codigos/<tarea_id>/status", methods=["GET"])
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT)
def integracion_actualizacion_codigos_estatus(tarea_id):
    """Status del job de actualización de códigos"""
    try:
        job = Job.fetch(tarea_id, connection=conn)
        status = job.get_status(refresh=True)

        if status is not None:
            if status == "failed":
                return {"estado": "Error", "avance": job.meta, "resultado": {}}, 502
            elif status == "finished":
                return {"estado": "Finalizado", "avance": 100, "resultado": job.result}, 200
            else:
                avance = 0 if job.meta == {} else job.meta["avance"]
                return {"estado": "Executando", "avance": avance, "resultado": {}}, 200

        return {"estado": "No disponible"}, 503
    except NoSuchJobError:
        return {"estado": f"Error: {tarea_id} no se encuentra registrada.", "avance": 0, "resultado": {}}, 404


@blp.route("/caracterizacion/notificador-etapa", methods=["POST"])
@use_args(SecurityHeaders(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.CREATE, ModuleEnum.MANAGEMENT)
def integracion_notificador_etapa(headers):
    """Genera un job asincrono para cargar de data de etapas"""
    tarea = queue.enqueue(
        actualiza_procedimientos_integraciones,
        job_timeout=os.getenv("JOB_TIME_OUT", 1800),
        result_ttl=os.environ.get("JOB_TTL_TIME", 5000),
    )
    # logger.info(tarea.id)
    return {"tarea_id": tarea.id}, 202


@blp.route("/caracterizacion/notificador-etapa/<tarea_id>/status", methods=["GET"])
@use_args(SecurityHeaders(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT)
def integracion_notificador_etapa_status(headers, tarea_id):
    """status de integracion notificador etapa por id"""

    try:
        job = Job.fetch(tarea_id, connection=conn)
        status = job.get_status(refresh=True)

        if status is not None:
            if status == "failed":
                return {"estado": "Error", "avance": job.meta, "resultado": {}}, 502
            elif status == "finished":
                # logger.info(job)
                return {"estado": "Finalizado", "avance": 100, "resultado": job.result}, 200
            else:
                avance = 0 if job.meta == {} else job.meta["avance"]
                return {"estado": "Executando", "avance": avance, "resultado": {}}, 200

        return {"estado": "No disponible"}, 503
    except NoSuchJobError:
        return {"estado": f"Error: {tarea_id} no se encuentra registrada.", "avance": 0, "resultado": {}}, 404


@blp.route("/caracterizacion/transacciones/status", methods=["PUT"])
@use_args(SecurityHeaders(), location="headers")
@jwt_required()
@check_permission(PermissionEnum.UPDATE, ModuleEnum.MANAGEMENT)
def integracion_notificador_etapa_status(headers, tarea_id):
    """status de integracion notificador etapa por id"""

    try:
        job = Job.fetch(tarea_id, connection=conn)
        status = job.get_status(refresh=True)

        if status is not None:
            if status == "failed":
                return {"estado": "Error", "avance": job.meta, "resultado": {}}, 502
            elif status == "finished":
                # logger.info(job)
                return {"estado": "Finalizado", "avance": 100, "resultado": job.result}, 200
            else:
                avance = 0 if job.meta == {} else job.meta["avance"]
                return {"estado": "Executando", "avance": avance, "resultado": {}}, 200

        return {"estado": "No disponible"}, 503
    except NoSuchJobError:
        return {"estado": f"Error: {tarea_id} no se encuentra registrada.", "avance": 0, "resultado": {}}, 404
