import os
import datetime
from flask import redirect, request, Response, g, make_response, jsonify
from flask_smorest import Blueprint, abort
from waitress import serve
import os, logging, uuid, json
from urllib.parse import urlsplit
from backend.modules.transaccion.functions import s3_actions
from backend.modules.transaccion.functions.transactions import (
    Transactions,
    TransactionException,
    OAENotFoundException,
    validate_delete_file,
)
from backend.modules.transaccion.models.errors import S3ObjectNotFound, NotZipFile, UserPermissions
from backend.modules.transaccion.models import validate_transactions
from backend.modules.transaccion.functions.file_validations import validate_data_types
from backend.modules.transaccion.functions import generals
from botocore.exceptions import ClientError
from backend.modules.transaccion.models.validate_transactions import SecurityHeaders
from webargs.flaskparser import use_args, parser
from webargs import fields
from werkzeug.exceptions import UnprocessableEntity, Forbidden, NotFound, MethodNotAllowed
from backend.modules.transaccion.business.periodos_service import fetch_preguntas_habilitadas
from backend.shared.periodos import estado_periodo_actual
from backend.shared.archivo_transacciones import eliminar as eliminar_archivo_transacciones
from backend.shared.auditoria_service.collector import AuditContext
from flask_jwt_extended import jwt_required
from backend.shared.jwt_connector.connector import verificar_token_en_before_request
from backend.shared.check_permission import check_permission
from backend.shared.constantes import PermissionEnum, ModuleEnum

logger = logging.getLogger(__name__)
blp = Blueprint("Transaccion", __name__, description="Operaciones de reporte")


@blp.route("/")
@jwt_required()
def get():
    message = "Hello World, reporte"
    return message, 200


# Audit Module
audit = AuditContext(queue_name=os.getenv("QUEUE_NAME_AUDIT", "auditoria"))

PERIODOS_NO_DISPONIBLE_EXCEP = "Servicio periodos no disponible, por excepción no esperada"
PERIODOS_NO_DISPONIBLE = "Servicio periodos no disponible"
FUERA_PERIODO = "Fuera del periodo definido"
EXTENSION_XLSX = ".xlsx"
PREFIX_CARGAS = "transacciones/cargas/"
CONTENT_TYPE = "application/json"
ERROR_PERFIL = "El perfil proporcionado no coincide con el RUT"
ERROR_PERMISOS = "No cuenta con los permisos para realizar esta acción"


@blp.errorhandler(TransactionException)
def handle_duplicated(e):
    response = json.dumps({"message": ["Error de ejecución interna"]})
    response.content_type = CONTENT_TYPE
    return response, 500


@blp.errorhandler(NotFound)
def handle_not_found_error(e):
    return json.dumps({"message": ["Página no encontrada"]}), 404


@blp.errorhandler(S3ObjectNotFound)
def handle_notfound(e):
    logger.error(e)
    response_data = {"message": "Error: no se encuentra el archivo indicado."}
    response = make_response(jsonify(response_data), 404)
    return response


@blp.errorhandler(NotZipFile)
def handle_notfound(e):
    logger.error(e)
    response_data = {"message": "Error: el archivo no tiene formato xlsx"}
    response = make_response(jsonify(response_data), 422)
    return response


@blp.errorhandler(UnprocessableEntity)
def handle_not_found_error(e):
    Response.content_type = CONTENT_TYPE
    response = json.dumps({"message": [str(e)]})
    return response, 422


@blp.errorhandler(OAENotFoundException)
def handle_not_found_error(e):
    return json.dumps({"message": ["Institución no existe"]}), 404


@blp.errorhandler(Exception)
def all_exeptions(e):
    from backend.shared.error_handler.http_errors import http_for_uncaught

    mapped = http_for_uncaught(e)
    if mapped:
        return mapped
    logger.exception(f"Error en handler:")
    logger.exception(f"Error - {str(e)}")
    Response.content_type = CONTENT_TYPE
    response = json.dumps({"message": [str(e)]})
    return response, 500


@blp.errorhandler(MethodNotAllowed)
def handle_method_not_allowed(e):
    response = jsonify({"Error": "Método HTTP no permitido"})
    response.status_code = e.code
    return response, 405


@blp.errorhandler(UserPermissions)
def handle_permissions_user(e):
    """
    Este handler valida los headers del usuario con respecto a lo que existe en BD.
    """
    response = jsonify({"Error": "Acceso de usuario no permitido"})
    return response, 401


@parser.error_handler
def handle_request_parsing_error(err, req, schema, *, error_status_code, error_headers):
    """
    Este handler procesa errores especificos del parser Flask/Marshmellow
    """
    logger.error(err)
    logger.error(schema)
    logger.error(error_status_code)
    logger.error(req)
    logger.error(error_headers)
    raise UnprocessableEntity(err)


def check_query_oae(oae_id_header, oae_query_string, perfil):
    if perfil in (1, 6):
        return oae_query_string
    if perfil == 7:
        if oae_id_header == oae_query_string:
            return oae_query_string
        instituciones = json.loads(Transactions().query_all_institutions(oae_id_header, 7))
        permitidas = {inst["id"] for inst in instituciones}
        if oae_query_string in permitidas:
            return oae_query_string
        raise UserPermissions
    if perfil in (2, 3, 4, 5, 8) and oae_id_header == oae_query_string:
        return oae_id_header
    raise UserPermissions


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
    error_response = verificar_token_en_before_request()
    if error_response:
        # evitamos el error 500
        return error_response

    metodo = request.method
    uri = request.url
    logger.info(f"Ingresando a before_request_func desde : {metodo} - {uri}")
    oae_request = request.headers.get("oae")
    current_cpat_period = fetch_preguntas_habilitadas(oae_request)
    current_cpat_period_id = current_cpat_period.get("periodo_id", 0)
    # If period = 0, transform to None to send it to Audit
    current_cpat_period_id = None if current_cpat_period_id == 0 else current_cpat_period_id
    g.data = {"current_cpat_period": current_cpat_period_id}

    if (
        request.path == "/transacciones/validacion"
        and request.method == "GET"
        or request.path == "/transacciones/archivo"
        and request.method == "DELETE"
    ):
        oae_id = request.args.get("oae_id")
        # save it in the app's context for the Audit module
        g.data["id_record"] = oae_id


@blp.route("/transacciones/filtro", methods=["GET"])
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.TRANSACTIONS)
@use_args(SecurityHeaders(), location="headers")
@use_args({"oae_id": fields.Int(required=True)}, location="query")
def validate_user_filter(headers, querystr):
    """
    Servicio que verifica si un usuario es administrador (ID 1), invitado ministerial (ID 7) o
    invitado general (ID 6). Si esto se cumple se debe
    mostrar un filtro con las instituciones, sino se devuelve vacio
    """

    rut = headers["rut"]
    oae_query_string = querystr["oae_id"]
    perfil = headers["perfil"]

    transactions = Transactions()

    logger.debug(f"Ingresando Usuario: {rut} con perfil ID: {perfil}")

    if perfil == 1 or perfil == 6 or perfil == 7:
        json_data = transactions.query_all_institutions(oae_query_string, perfil)
        return json_data
    else:
        logger.debug(
            f"El usuario que ha ingresado no es administrador, invitado general o invitado ministerial {perfil}"
        )
        return [{}]


@blp.route("/transacciones/descargas/template_transaccion", methods=["GET"])
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.TRANSACTIONS)
@use_args(SecurityHeaders(), location="headers")
@use_args({"oae_id": fields.Int(required=True)}, location="query")
def download_template_transaction(headers, querystr):
    """
    Servicio para descargar una plantilla de transaccion de una institucion (OAE)
    """
    oae_id_header = headers["oae"]
    rut = headers["rut"]
    oae_query_string = querystr["oae_id"]
    perfil = headers["perfil"]

    transactions = Transactions()

    resultado = transactions.valida_perfil(rut, oae_id_header, perfil)

    if resultado != True:
        return {"message": ERROR_PERFIL}, 403

    # Obtener permisos del perfil. Requiere permiso Descargar = True
    permisos = json.loads(transactions.valida_permisos(perfil))
    logger.debug(f"Permisos recibidos: {permisos}")

    if permisos["descargar"] != True:
        return {"message": ERROR_PERMISOS}, 403

    logger.debug(
        f"Ingresando Usuario: {rut} con perfil ID: {perfil} para descargar template de transacciones de la OAE: {oae_query_string}"
    )

    logger.debug("Procesando template")
    logger.debug(f"Ruta desde donde se descarga el archivo: {os.getenv('S3_BUCKET_NAME')}")

    oae_id = check_query_oae(oae_id_header, oae_query_string, perfil)

    response = transactions.generate_transactions_file(oae_id, rut)

    if response:
        url = s3_actions.get_s3_url(
            action="get_object",
            bucket_name=os.getenv("S3_BUCKET_NAME"),
            prefix="transacciones/descargas/" + str(oae_id),
            file_name="transacciones.xlsx",
        )
        logger.debug("URL prefirmada de transacciones generada para OAE %s", oae_id)
        return url, 200
    else:
        return {"message": ["No existen datos para la institución"]}, 200


@blp.route("/transacciones/uploadurl", methods=["GET"])
@jwt_required()
@check_permission(PermissionEnum.CREATE, ModuleEnum.TRANSACTIONS)
@use_args(SecurityHeaders(), location="headers")
@use_args({"nombre_original": fields.Str(required=True), "oae_id": fields.Int(required=True)}, location="query")
def get_upload_url(headers, querystr):
    """
    Servicio que genera una URL para cargar una plantilla de transaccion en S3 asociado a una institucion
    """

    oae_id_header = headers["oae"]
    nombre_original = querystr["nombre_original"]
    rut = headers["rut"]
    oae_query_string = querystr["oae_id"]

    # Validar perfil y oae para la que solicitan los datos

    transactions = Transactions()
    perfil = headers["perfil"]
    oae_id = check_query_oae(oae_id_header, oae_query_string, perfil)

    resultado = transactions.valida_perfil(rut, oae_id_header, perfil)
    if resultado != True:
        return {"message": ERROR_PERFIL}, 403

        # Obtener permisos del perfil. Requiere permiso Agregar = True
    permisos = json.loads(transactions.valida_permisos(perfil))
    logger.debug(f"Permisos recibidos: {permisos}")

    if permisos["agregar"] != True:
        return {"message": ERROR_PERMISOS}, 403

    logger.info(
        f"Ingresando Usuario: {rut} con perfil ID: {perfil} para subir archivo de transacciones de la OAE: {oae_id}"
    )

    if perfil != 1:
        logger.debug(f"El usuario que ha ingresado no es administrador")

        # Validacion de periodos para usuarios no administrador
        try:
            body, _ = estado_periodo_actual(oae_id, "transacciones")
        except Exception:
            logger.exception(PERIODOS_NO_DISPONIBLE)
            return {"message": PERIODOS_NO_DISPONIBLE_EXCEP}, 503

        if body.get("periodo_abierto") != True:
            return {"message": FUERA_PERIODO}, 423

    logger.debug("Generando upload URL")
    transaction_id = str(uuid.uuid4())

    logger.debug(f"UUID generado para la transaccion: {transaction_id}")

    # Obtener periodo actual para el archivo de transacciones
    transactions = Transactions()

    periodo_id = transactions.query_periodo(oae_id)
    logger.debug(f"El id del periodo recibido es: {periodo_id}")

    body = generals.generate_body(transaction_id, nombre_original, oae_id, rut, periodo_id)

    register_transaction = transactions.save_transaction(body, oae_id)
    if register_transaction:
        logger.debug(f"Resultado de la llamada a la base de datos: {register_transaction}")
        bucket_name = os.getenv("S3_BUCKET_NAME")
        s3_actions.diagnostico_bucket(bucket_name)
        try:
            url = s3_actions.get_s3_url(
                action="put_object",
                bucket_name=bucket_name,
                prefix=PREFIX_CARGAS + str(oae_id),
                file_name=transaction_id + EXTENSION_XLSX,
            )
        except Exception:
            logger.exception(
                f"No se pudo generar la URL de subida a S3: bucket={bucket_name} "
                f"transaccion={transaction_id} oae={oae_id}"
            )
            raise
        # Solo host y path: el query string lleva la firma y el access key
        url_partes = urlsplit(url)
        logger.info(f"URL de subida generada: {url_partes.scheme}://{url_partes.netloc}{url_partes.path}")
        result = {"url": url, "transaccion_id": transaction_id}
        return result, 200
    else:
        return {"message": "Error en el sistema, ya existe un registro para la institución"}, 500


@blp.route("/transacciones/validacion", methods=["GET"])
@jwt_required()
@check_permission(PermissionEnum.CREATE, ModuleEnum.TRANSACTIONS)
@use_args(SecurityHeaders(), location="headers")
@use_args({"nombre_archivo": fields.UUID(required=True), "oae_id": fields.Int(required=True)}, location="query")
@audit.web_audit(seccion="transacciones/archivo")
def validate_file_transactions(headers, querystr):
    """
    Servicio que realiza la validación del archivo xlsx de transacciones que sube el usuario a la plataforma
    """

    logger.info("Ingresando a la función que valida el archivo xlsx en S3")

    oae_id_header = headers["oae"]
    rut = headers["rut"]
    oae_query_string = querystr["oae_id"]
    nombre_archivo = querystr["nombre_archivo"]
    perfil = headers["perfil"]

    transactions = Transactions()

    resultado = transactions.valida_perfil(rut, oae_id_header, perfil)
    if resultado != True:
        return {"message": ERROR_PERFIL}, 403

    permisos = json.loads(transactions.valida_permisos(perfil))
    if permisos["agregar"] != True:
        return {"message": ERROR_PERMISOS}, 403

    oae_id = check_query_oae(oae_id_header, oae_query_string, perfil)

    if perfil != 1:
        try:
            body, _ = estado_periodo_actual(oae_id, "transacciones")
        except Exception:
            logger.exception(PERIODOS_NO_DISPONIBLE)
            return {"message": PERIODOS_NO_DISPONIBLE_EXCEP}, 503

        if body.get("periodo_abierto") != True:
            return {"message": FUERA_PERIODO}, 423

    archivo_registrado = transactions.select_transaction_register(oae_id)
    if not archivo_registrado or str(archivo_registrado) != str(nombre_archivo):
        logger.warning(
            "Intento de validar archivo no registrado en archivo_transacciones: oae=%s recibido=%s registrado=%s",
            oae_id,
            nombre_archivo,
            archivo_registrado,
        )
        return {"message": "El archivo indicado no corresponde al registro activo de la institución."}, 404

    logger.debug(f"Validacion de nombre_archivo: {nombre_archivo} para oae_id: {oae_id}")
    logger.info(f"nombre-bucket {os.getenv('S3_BUCKET_NAME')} - prefix {PREFIX_CARGAS}")
    # Validar formato xlsx
    excel_file = s3_actions.read_s3_object(
        bucket_name=os.getenv("S3_BUCKET_NAME"),
        prefix=PREFIX_CARGAS + str(oae_id),
        file_name=str(nombre_archivo) + EXTENSION_XLSX,
    )
    logger.info(os.getenv("S3_BUCKET_NAME"))
    if excel_file["xlsx_valid"] == 0:
        logger.debug("Formato excel validado")

        validation_response, is_valid = validate_data_types(excel_file["content"], oae_id, rut, nombre_archivo)

        if not is_valid:
            logger.debug(f"Se encuentran fallas en la validacion del archivo: {validation_response}")
            response = make_response(jsonify(validation_response), 422)
            return response

        logger.debug("Llamando a la funcion que extrae los datos")

        excel_actualizado = s3_actions.extract_transactions_file(excel_file["content"])

        save = transactions.save_transactions_detail(excel_actualizado, nombre_archivo, oae_id, rut)

        # Transformar dataframe 'excel_actualizado' a json
        excel_actualizado_json = excel_actualizado.to_json(orient="records")
        logger.debug(f"Valor del json archivo excel json: {excel_actualizado_json}")
        # Guardar en el contexto de flask
        g.data_archivo = excel_actualizado_json

        if save:
            logger.debug("Transacciones cargadas, status code: 200")
            response_data = {"message": ["Transacciones cargadas"]}
            response = make_response(jsonify(response_data), 200)
            return response
        else:
            logger.debug("Error al almacenar las transacciones cargadas, status code: 422")
            response_data = {"message": ["Fallo al cargar las transacciones"]}
            response = make_response(jsonify(response_data), 422)
            return response


@blp.route("/transacciones/datos", methods=["GET"])
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.TRANSACTIONS)
@use_args(SecurityHeaders(), location="headers")
@use_args({"oae_id": fields.Int(required=True)}, location="query")
def get_total_transactions(headers, querystr):
    """
    Servicio para generar el total de las transacciones de una institucion.
    """
    logger.info(f"Funcion get_total_transactions para gráfico")

    oae_id_header = headers["oae"]
    rut = headers["rut"]
    oae_query_string = querystr["oae_id"]
    perfil = headers["perfil"]

    transactions = Transactions()

    resultado = transactions.valida_perfil(rut, oae_id_header, perfil)
    if resultado != True:
        return {"message": ERROR_PERFIL}, 403

    # Obtener permisos del perfil. Requiere permiso Ver = True
    permisos = json.loads(transactions.valida_permisos(perfil))
    logger.info(f"Permisos recibidos: {permisos}")

    if permisos["ver"] != True:
        return {"message": ERROR_PERMISOS}, 403

    logger.info(f"Obteniendo el total transacciones para OAE: {oae_query_string} usando RUT: {rut}")
    oae_id = check_query_oae(oae_id_header, oae_query_string, perfil)

    total_transacciones = transactions.get_transactions(oae_id)
    logger.info(total_transacciones)
    return total_transacciones


@blp.route("/transacciones/archivo", methods=["GET"])
@jwt_required()
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.TRANSACTIONS)
@use_args(SecurityHeaders(), location="headers")
@use_args({"oae_id": fields.Int(required=True)}, location="query")
def validate_transaction_file_exists(headers, querystr):
    """
    Servicio que verifica que un exista un archivo para la OAE
    """
    oae_id_header = headers["oae"]
    rut = headers["rut"]
    oae_query_string = querystr["oae_id"]
    perfil = headers["perfil"]

    transactions = Transactions()
    resultado = transactions.valida_perfil(rut, oae_id_header, perfil)
    if resultado != True:
        return {"message": ERROR_PERFIL}, 403

    oae_id = check_query_oae(oae_id_header, oae_query_string, perfil)

    # Validar si el archivo debe eliminarse o no por regla de periodos
    delete_validation = validate_delete_file(oae_query_string, rut)
    logger.debug(f"El resultado de la validacion de eliminación es la accion: {delete_validation}")

    resultado = transactions.valida_perfil(rut, oae_id_header, perfil)
    if resultado != True:
        return {"message": ERROR_PERFIL}, 403

    oae_id = check_query_oae(oae_id_header, oae_query_string, perfil)

    logger.debug(f"Ingresando Usuario: {rut} con perfil ID: {perfil}")

    # Obtener permisos del perfil. Requiere permiso Borrar = True
    permisos = json.loads(transactions.valida_permisos(perfil))
    logger.debug(f"Permisos recibidos: {permisos}")

    logger.debug("Ejecutando check: Archivo transacciones existe")
    file_data = Transactions().verify_file_exists(oae_id)

    if perfil == 1 and permisos["borrar"] == True:
        delete_button = "activo"

    elif perfil in range(2, 9):
        logger.debug(f"El usuario que ha ingresado no es administrador, perfil: {perfil}")

        # Validacion de periodos para usuarios no administrador
        body, _ = estado_periodo_actual(headers["oae"], "transacciones")
        logger.debug(f"Respuesta de periodos: {body}")

        if body.get("periodo_abierto") != True:
            delete_button = "inactivo"
            upload_file = "inactivo"
            logger.debug(f"Boton eliminar: {delete_button} Boton upload: {upload_file}, graphical_mode: inactivo")
            return {
                "message": file_data,
                "delete_button": delete_button,
                "upload_file": upload_file,
                "graphical_mode": "inactivo",
            }, 200

            # if permisos['borrar'] is True and transactions.valida_eliminacion_trx(oae_query_string) == 1:
        if permisos["borrar"] == True:
            logger.debug("Boton borrar archivo activo")
            delete_button = "activo"
        else:
            logger.debug("Boton borrar archivo inactivo")
            delete_button = "inactivo"
    else:
        logger.error("El rut no existe en la base de datos o no tiene permisos")
        return {"message": "El usuario no existe o no tiene permisos"}, 401

        # Obtener permisos del perfil. Requiere permiso Agregar = True
    if permisos["agregar"] == True:
        upload_file = "activo"
    else:
        upload_file = "inactivo"

    logger.debug("Retornando respuesta")
    logger.debug(f"Boton eliminar: {delete_button} Boton upload: {upload_file}, graphical_mode: activo")
    return {
        "message": file_data,
        "delete_button": delete_button,
        "upload_file": upload_file,
        "graphical_mode": "activo",
    }, 200


@blp.route("/transacciones/archivo", methods=["DELETE"])
@jwt_required()
@check_permission(PermissionEnum.DELETE, ModuleEnum.TRANSACTIONS)
@use_args(SecurityHeaders(), location="headers")
@use_args({"oae_id": fields.Int(required=True)}, location="query")
@audit.web_audit(seccion="transacciones/archivo")
def delete_transaction_file(headers, querystr):
    """
    Servicio que elimina una transaccion de la base de datos y luego lo borra en Amazon S3
    """

    logger.info(
        "Llamando a la función que elimina un registro de archivo de transaccion de la bd y luego borra el archivo xlsx en S3"
    )

    response, status_code = eliminar_archivo_transacciones(
        rut=headers["rut"],
        oae_header=headers["oae"],
        perfil=headers["perfil"],
        oae_id=querystr["oae_id"],
    )
    logger.info(f"Resultado de eliminar archivo de transacciones: {status_code} {response}")
    return response, status_code
