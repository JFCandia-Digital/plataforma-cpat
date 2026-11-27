import logging, os, uuid
from io import BytesIO
from flask import Flask, json, jsonify, request, Response, g, send_file
from waitress import serve  # No eliminar.Se usa en prod
from flask_cors import CORS
from flask_talisman import Talisman
from werkzeug.exceptions import InternalServerError, NotFound, UnprocessableEntity
from webargs.flaskparser import use_args, parser
from backend.shared.auditoria_service.collector import AuditContext
from marshmallow import fields, ValidationError

from backend.modules.contenido.utils.docs import (
    create_document,
    delete_document,
    find_documents,
    update_document,
    cert_s3_parts,
    tipo_archivo_permitido,
    ubicacion_permitida,
    TIPOS_ARCHIVO_PERMITIDOS,
)
from backend.modules.administracion.utils.list_cache import table_get, bust_tables
from backend.modules.contenido.functions.s3_actions import generate_presigned_url, get_s3_object
from backend.modules.contenido.functions.send_notification import simple_notification_connector
from backend.modules.contenido.utils.notification import (
    create_notification,
    delete_notification,
    find_notifications,
    update_notification,
    find_auto_notifications,
    upsert_automatic_notifications,
    delete_automatic_notification,
)
from backend.modules.contenido.notifications.encryptors import Base64NotificationEncryptor
from backend.modules.contenido.notifications.models import Notification
from backend.modules.contenido.notifications.services import DGDEmailNotificationService
from backend.modules.contenido.models.errors import (
    Duplicated,
    IdNotFound,
    PresignedUrlException,
    SendNotificationException,
)
from backend.modules.contenido.utils.periodos_service import fetch_preguntas_habilitadas
from backend.modules.contenido.utils.manage_period_id_redis import save_period_id_redis, get_period_id_redis
from backend.modules.contenido.models.resources import (
    Documento,
    HelpDoc,
    NotificationSchema,
    SendAutomaticNotificationSchema,
    SendNotificationSchema,
    SecurityCredentials,
    AutoNotificationSchema,
    FaqSchema,
    BrechaRecomendacionSchema,
)
from backend.modules.contenido.utils.helpdocs import delete_help_doc, get_help_document, upsert_help_doc
from backend.modules.contenido.utils.help_section import (
    get_faq,
    get_help_desk,
    get_manuals,
    insertar_faq,
    actualizar_faq,
    eliminar_faq,
    obtener_faq,
    actualizar_orden_faq,
    obtener_recomendaciones,
    update_brechas_recomendacion,
)

from backend.shared.check_permission import check_permission
from flask_smorest import Blueprint
from backend.shared.constantes import PermissionEnum, ModuleEnum

app = Blueprint("Contenido", __name__, description="Servicio de Contenido")

logger = logging.getLogger(__name__)

audit = AuditContext(queue_name=os.getenv("QUEUE_NAME_AUDIT", "auditoria"))

MSG_SUCCESFUL_DELETE = "Registro eliminado exitosamente"
MSG_TIPO_NO_PERMITIDO = "Tipo de archivo no permitido. Use pdf, png o jpg."


@app.errorhandler(Duplicated)
def handle_duplicated(e):

    response = {"message": str(e)}
    Response.content_type = "application/json"
    return response, 409


"""
Para las entidades que no corresponden con lo que se esperan o
no cumplen con la estructura definidas en las entradas.
"""


@app.errorhandler(UnprocessableEntity)
def handle_exceptione(e):
    error = str(e.description).replace("'", '"')
    response = json.loads(error)
    logger.info(response)
    Response.content_type = "application/json"
    return response, 422


"""
Para estandarizar los errores internos.
"""


@app.errorhandler(InternalServerError)
def handle_internal_error(e):
    return e.description, 500


@app.errorhandler(Exception)
def handle_others_errors(e):
    from backend.shared.error_handler.http_errors import http_for_uncaught

    mapped = http_for_uncaught(e)
    if mapped:
        return mapped
    logger.exception("Error desconocido")
    return str(e), 500


@app.errorhandler(IdNotFound)
def handle_id_not_found(e):
    logger.error(e)
    return {"message": "Id no encontrado"}, 404


@app.errorhandler(NotFound)
def handle_notfound(e):
    logger.error(e)
    if request:
        logger.error(f"El endpoint que intentaste consumir es: {request.method} - {request.path}")
    return {"message": "Registro no encontrado"}, 404


@app.errorhandler(SendNotificationException)
def handle_send_notification_schema(e):
    logger.error(e)
    return {"message": "Error en el servicio de envio de notificaciones", "error": str(e)}, 500


@app.errorhandler(PresignedUrlException)
def handle_presigned_url_schema(e):
    logger.error(e)
    return {"message": f"Error en el servicio de generación de la presigned url: {e}"}, 500


"""
Controlador de excepciones a nivel de schemas de entrada y salida especificadas
con Marshmellow. El error que se maneja acà es el 422
"""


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


"""
Función para healthcheck
"""


@app.route("/", methods=["GET", "OPTIONS"])
def health():
    return "alive"


###################

### Before request

###################


@app.before_request
def before_request_func():
    """
    Used for saving the Period ID in the Audit module.

    Gets the current period ID from the Redis cache. If it is not found,
    it gets it from the Admin Module. Then it saves it in the Redis cache.
    Finally, it sets the Period ID in the app context for the Audit module.

    """
    # for rule in app.url_map.iter_rules():
    #     logger.info(f"{rule.endpoint}: {rule.methods} {rule.rule}")
    # logger.info('Before request...')
    # logger.info(f'Processing request.path: {request.path}.')
    current_cpat_period_redis = get_period_id_redis()
    if current_cpat_period_redis:
        g.data = {"current_cpat_period": current_cpat_period_redis}
    else:
        oae_request = request.headers.get("oae")
        current_cpat_period = fetch_preguntas_habilitadas(oae_request)
        current_cpat_period_id = current_cpat_period.get("periodo_id", 0)
        save_period_id_redis(current_cpat_period_id)
        # If period = 0, transform to None to send it to Audit
        current_cpat_period_id = None if current_cpat_period_id == 0 else current_cpat_period_id
        # logger.info(f"Periodo enviado a audit: {current_cpat_period_id}")
        g.data = {"current_cpat_period": current_cpat_period_redis}
    # logger.info(f'Antes de ir al metodo')


######################

### SECCIÓN DE PROCESAMIENTO DE DOCUMENTOS DESCARGABLES O RECURSOS

# Servicios:
# '/contenidos/documentos': Listar documentos disponibles
#     GET, POST, PATCH, DELETE

#######################


@app.route("/contenidos/upload_file_url", methods=["GET"])
@check_permission(PermissionEnum.CREATE, ModuleEnum.MANAGEMENT)
def get_upload_signed_url():
    """
    Función que genera una presigned url y carga de archivos

    Requiere:
        - doc_id: id del documento
        - document_type: tipo de documento
    Retorna:
        - url: url signed para carga de archivo
    """
    logger.info("Generando pre-signed URL para subida a S3")
    # obtener de los params
    doc_id = request.args.get("id") or ""
    document_type = request.args.get("document_type") or ""
    if not tipo_archivo_permitido(document_type):
        return {"message": MSG_TIPO_NO_PERMITIDO}, 400
    try:
        uuid.UUID(doc_id)
    except ValueError:
        return {"message": "El id de documento no es válido"}, 400
    # La key debe ser la del registro ya creado: sin esto se podía firmar cualquier documentos/<id>.<tipo>
    rows = find_documents(**{"id": doc_id})
    if (
        not rows
        or rows[0].get("doc_type") != 1
        or str(rows[0].get("document_type") or "").lower() != document_type.lower()
    ):
        return {"message": "Documento no encontrado"}, 404
    try:
        # Generar presigned url
        key = doc_id + "." + document_type  # document key for saving the file in S3
        signed_url = generate_presigned_url(
            action="put_object",
            bucket_name=os.getenv("S3_BUCKET_NAME"),
            prefix=os.getenv("S3_BUCKET_PREFIX"),
            file_name=key,
        )

        return {"url": signed_url}, 200
    # exception for cant concatenate str to NoneType
    except Exception as e:
        logger.exception(f"Error al obtener URL signed: {e}")
        raise PresignedUrlException(e)


@app.route("/contenidos/download_file_url", methods=["GET"])
@check_permission(PermissionEnum.READ_ALL, (ModuleEnum.MANAGEMENT, ModuleEnum.RESOURCES, ModuleEnum.HELP))
@use_args(
    {
        "doc_title": fields.String(required=True),
        "document_type": fields.String(required=True),
        "id": fields.String(required=True),
    },
    location="query",
)
def get_download_signed_url(qry_string):
    """
    Función para generar URL pre-signed para descarga
    params:
        id: el id del archivo a generar su pre-signed URL.
        doc_title: el titulo del documento.
        document_type: el tipo de documento.
    return:
        url: url signed para descarga
    """
    doc_id = qry_string.get("id")
    document_type = qry_string.get("document_type")
    logger.info(f"Generando URL signed para descarga de archivo")

    try:
        key = doc_id + "." + document_type  # document key for searching the file in S3
        signed_url = generate_presigned_url(
            action="get_object",
            bucket_name=os.getenv("S3_BUCKET_NAME"),
            prefix=os.getenv("S3_BUCKET_PREFIX"),
            file_name=key,
            file_alias=f"{qry_string.get('doc_title')}.{document_type}",
        )
        return {"url": signed_url}, 200

    except TypeError:
        logger.exception("Error al obtener URL signed: Campos faltantes")
        return {"message": "Error al obtener URL: Campos faltantes"}, 422
    except Exception as e:
        raise PresignedUrlException(f"Error al obtener URL signed: {e}")


@app.route("/contenidos/archivo/<uuid:id_doc>", methods=["GET"])
@check_permission(PermissionEnum.READ_ALL, (ModuleEnum.MANAGEMENT, ModuleEnum.RESOURCES, ModuleEnum.HELP))
def servir_archivo_documento(id_doc):
    """Stream same-origin. vue-pdf no debe fetch al bucket (CORS + 400 de firma/región)."""
    rows = find_documents(**{"id": id_doc})
    if not rows:
        return {"message": "Archivo no encontrado"}, 404
    doc = rows[0]
    bucket, prefix, file_name = cert_s3_parts(doc.get("document_location") or "")
    if not bucket or not file_name:
        return {"message": "Ubicación de archivo incompleta"}, 404
    if not ubicacion_permitida(prefix, file_name):
        logger.warning(f"archivo id={id_doc} fuera del prefijo de documentos: {prefix}/{file_name}")
        return {"message": "Archivo no encontrado"}, 404
    try:
        payload, _ = get_s3_object(bucket, prefix, file_name)
    except PresignedUrlException:
        logger.exception(f"S3 get_object id={id_doc} bucket={bucket} key={prefix}/{file_name}")
        return {"message": "Archivo no disponible en el almacén"}, 404
    ext = str(doc.get("document_type") or "bin").lstrip(".")
    filename = f"{doc.get('title') or doc.get('doc_title') or id_doc}.{ext}"
    # El ContentType guardado en S3 lo eligió quien subió el archivo: no se usa
    mimetype = TIPOS_ARCHIVO_PERMITIDOS.get(ext.lower())
    as_attachment = mimetype is None or str(request.args.get("download") or "") in ("1", "true", "True")
    return send_file(
        BytesIO(payload),
        mimetype=mimetype or "application/octet-stream",
        as_attachment=as_attachment,
        download_name=filename,
        max_age=60,
    )


@app.route("/contenidos/documentos/<id_doc>", methods=["DELETE"])
@check_permission(PermissionEnum.DELETE, ModuleEnum.MANAGEMENT)
@audit.web_audit(seccion="/contenidos/documentos/<id>")
def eliminar_documento(id_doc):
    """
    Servicio eliminar el registro de metadata de un documento.
    """

    logger.info("Eliminando documento")
    delete_document(id_doc)
    bust_tables("documentos")
    return {"message": MSG_SUCCESFUL_DELETE}, 200


@app.route("/contenidos/documentos", methods=["GET"])
@check_permission(PermissionEnum.READ_ALL, (ModuleEnum.MANAGEMENT, ModuleEnum.RESOURCES))
def listar_documentos():
    """
    Servicio para obtener uno o todos los documentos
    Si se provee id, retorna el array items con un item,
    Si no se provee id, retorna un array con todos los items
    """
    params = {}
    if "id" in request.args:
        params.update({"id": request.args["id"]})

    logger.debug(f"Params: {params}")
    response = find_documents(**params)
    return {"items": response}, 200

    # def loader():
    #     return {'items': find_documents(**params)}, 200

    # headers = {
    #     'oae': request.headers.get('oae') or request.headers.get('Oae'),
    #     'perfil': request.headers.get('perfil') or request.headers.get('Perfil'),
    # }
    # body, status_code = table_get('documentos', headers, params, loader)
    # return body, status_code


@app.route("/contenidos/documentos", methods=["POST"])
@check_permission(PermissionEnum.CREATE, ModuleEnum.MANAGEMENT)
@use_args(Documento(), location="json")
def crear_registro_documento(data):
    """
    Servicio crear un registro de documento en la BD. El registro
    apunta a la ubicacion fisica del archivo
    """
    if data.get("doc_type") == 1 and not tipo_archivo_permitido(data.get("document_type")):
        return {"message": MSG_TIPO_NO_PERMITIDO}, 400
    user = request.headers.get("rut")
    data.update({"creado_por": user, "modificado_por": user})
    logger.info("Ingresando al servicio de creacion de documento")
    logger.debug(data)
    try:
        if "id" not in data:
            logger.info(f"Creando id para post document")

            data.update({"id": str(uuid.uuid4())})
        id_doc = create_document(data)
    except Duplicated:
        logger.error("Registro duplicado")
        return {"message": "Registro duplicado"}, 409
    else:
        bust_tables("documentos")
        return {"message": f"Registro creado exitosamente", "id": id_doc, "id: ": id_doc}, 201


"""
Corregir DELETE por que no acepta body en swagger
"""


@app.route("/contenidos/documentos", methods=["PATCH"])
@check_permission(PermissionEnum.UPDATE, ModuleEnum.MANAGEMENT)
@use_args(Documento(update=True), location="json")
@audit.web_audit(seccion="contenidos/documentos")
def actualizar_documento(data):
    """
    Servicio para descargar una plantilla de transaccion de una institucion
    """
    logger.debug(f"Actualizando documento {data}")
    if data.get("doc_type") == 1 and data.get("document_type") and not tipo_archivo_permitido(data["document_type"]):
        return {"message": MSG_TIPO_NO_PERMITIDO}, 400
    user = request.headers.get("rut")
    data.update({"modificado_por": user})
    logger.info(f"Data: {data}")
    iddoc = update_document(data)
    bust_tables("documentos")
    return {"iddoc": iddoc}, 201


"""
SECCION CONTROL Y ADMINISTRACIÓN DE AYUDA HTML CONTEXTUAL

Recursos:

/ayuda

"""

"""
inserta o actualiza un documento
"""


@app.route("/contenidos/ayuda", methods=["POST", "PATCH"])
@check_permission(PermissionEnum.UPDATE, ModuleEnum.MANAGEMENT)
@use_args(HelpDoc(), location="json")
@audit.web_audit(seccion="/contenidos/ayuda")
def create_doc_ayuda(document):
    """
    Guarda documentos de ayuda, ya sea con una pagina o multiples paginas
    Una de las labores de esta funciona, es crear el formato en el cual se
    guardan y el destino: S3, file u otro tipo.
    """
    logger.info("Creando documento de ayuda")

    headers = request.headers
    id_doc = None
    if request.method == "POST":
        try:
            id_doc = upsert_help_doc(headers, document)
        except Duplicated:
            response = jsonify({"message": "Se intento crear un registro duplicado (id_doc y pagina)"})
            response.status_code = 409  # Código de estado HTTP 409 (Conflict)
            return response
        return {"message": "Registro creado exitosamente", "id": id_doc}, 201

    elif request.method == "PATCH":
        id_doc = upsert_help_doc(headers, document, update=True)

    else:
        return {}, 501
    logger.info(id_doc)
    if id_doc is None:
        return {"message": "Sin modificación o no encontrado"}, 304
    else:
        return {"message": f"{id_doc} Actualizado"}, 200


@app.route("/contenidos/ayuda", methods=["GET"])
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT)
def get_all_docs_ayuda():
    """
    Obtiene informacion de los documentos de ayuda existentes
    """
    logger.info("obteniendo todos los contenidos de ayuda")

    params = {}
    document = get_help_document(**params)
    if len(document) > 0:
        return {"items": document}, 200
    return {"items": []}, 200


@app.route("/contenidos/ayuda/<int:id>", methods=["DELETE"])
@check_permission(PermissionEnum.DELETE, ModuleEnum.MANAGEMENT)
@audit.web_audit(seccion="/contenidos/ayuda/<id>")
def delete_doc_ayuda(id):
    """
    Elimina un documento de ayuda y sus paginas.  Los errores son
    controlados por el handler declarado arriba.
    """
    logger.info(f"Eliminando registro : {id}")
    delete_help_doc(id)
    return {"message": MSG_SUCCESFUL_DELETE}, 200


@app.route("/contenidos/ayuda/<id>", methods=["GET"])
@check_permission(
    PermissionEnum.READ_ALL,
    (
        ModuleEnum.HOME,
        ModuleEnum.RECORDS,
        ModuleEnum.MANAGEMENT,
        ModuleEnum.TEAM,
        ModuleEnum.TRANSACTIONS,
        ModuleEnum.HELP,
        ModuleEnum.REPORTS,
        ModuleEnum.RESOURCES,
    ),
    default_module=ModuleEnum.HOME,
)
def get_doc_ayuda(id):
    params = {}
    params.update({"id": id})
    document = get_help_document(**params) or []
    items = [row for row in document if isinstance(row, dict)]
    body = {"items": items}
    return Response(json.dumps(body, default=str), status=200, mimetype="application/json")


################################

# Servicio:
#     '/contenidos/notifications': Manejo de los datos de las notificaciones

#     Metodos:
#         GET, POST, PUT

#         DELETE: No se maneja. El usuario no elimina.

################################


@app.route("/contenidos/notificaciones", methods=["GET"])
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT)
def get_all_notifications():

    logger.info(f"Obteniendo notificaciones")
    params = {}
    response = find_notifications(**params)
    body = {"items": response}
    return Response(json.dumps(body), status=200, mimetype="application/json")


# Obtener un template específico por su ID
@app.route("/contenidos/notificaciones/<uuid:template_id>", methods=["GET"])
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT)
def get_notification_by_id(template_id):
    logger.info(f"Obteniendo notificaciones por id:{template_id}")

    params = {"id": template_id}
    response = find_notifications(**params)
    return {"items": response}, 200


@app.route("/contenidos/notificaciones", methods=["POST"])
@check_permission(PermissionEnum.CREATE, ModuleEnum.MANAGEMENT)
# @audit.web_audit(seccion='administracion/notificacion', audit_after=True)
@use_args(NotificationSchema(), location="json")
def save_notification_data(notificacion):
    """
    Guarda los datos de una notificación.
    """
    notificacion.update({"id": str(uuid.uuid4())})
    id_notificacion = create_notification(notificacion, audit=audit)
    # g.data = notificacion
    if notificacion["status"] == 200:
        return {
            "message": f"Registro creado exitosamente",
            "id": id_notificacion,
            "envio_correo": notificacion["status"],
        }, 201
    else:
        return {"message": f"Error interno del servidor"}, 500


@app.route("/contenidos/notificaciones", methods=["PUT"])
@check_permission(PermissionEnum.UPDATE, ModuleEnum.MANAGEMENT)
@use_args(NotificationSchema(update=True), location="json")
@audit.web_audit(seccion="/contenidos/notificaciones")
def edit_notification_data(notificacion):
    """
    Guarda los datos editados de una notificación.
    """
    logger.info("Ingresando al servicio de actualización de notificaciones")

    user = request.headers.get("rut")
    try:
        notificacion.update({"updated_by": user})

        id_notificacion = update_notification(notificacion)

        return {"message": f"Registro actualizado exitosamente", "id": id_notificacion}, 200
    except IdNotFound:
        return {"message": f"Registro no encontrado"}, 404


@app.route("/contenidos/notificaciones/<id_notification>", methods=["DELETE"])
@check_permission(PermissionEnum.DELETE, ModuleEnum.MANAGEMENT)
@audit.web_audit(seccion="/contenidos/notificaciones/<id_notification>")
def delete_notification_data(id_notification):
    """
    Elimina los datos de una notificación.
    """
    logger.info("Eliminando notificacion")
    delete_notification(id_notification)

    return {"message": "Registro eliminado exitosamente"}, 200


################################
### Envio de notificaciones simples.

## Recursos:

# /contenidos/enviar_notificacion
################################


@app.route("/contenidos/enviar_notificacion", methods=["POST"])
@check_permission(PermissionEnum.CREATE, ModuleEnum.MANAGEMENT)
@audit.web_audit(seccion="/contenidos/enviar_notificacion")
@use_args(SendNotificationSchema(), location="json")
def send_notification_proxy(notification_data):
    """
    Envia una notificación simple a uno o varios usuarios.
    Forma parte de las notificaciones de /notifications de CPAT.
    No es lo mismo que /contenidos/notificaciones_automaticas.
    """
    logger.info("Enviando notificacion simple.")
    sent_response = simple_notification_connector(notification_data)
    return {"message": f"El servicio de envio de mensajes respondio: {sent_response}"}, 200


######################################

### Sección notificaciones Automaticas

######################################


@app.route("/contenidos/notificaciones_automaticas", methods=["POST"])
@check_permission(PermissionEnum.CREATE, ModuleEnum.MANAGEMENT)
@use_args(AutoNotificationSchema(), location="json")
@use_args(SecurityCredentials(), location="headers")
@audit.web_audit(seccion="/contenidos/notificaciones_automaticas")
def create_automatic_notification(notification_data, headers):
    """
    Servicio registrar una notificacion automatica del modulo Contenidos
    """
    logger.info("Creando notificacion automatica")

    id_notification = upsert_automatic_notifications(notification_data, headers)
    return {"message": "Registro creado exitosamente", "id": id_notification}, 201


@app.route("/contenidos/notificaciones_automaticas", methods=["GET"])
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT)
def get_all_automatic_notifications():
    """
    Servicio obtener todas las notificaciones automaticas del modulo Contenidos
    """
    logger.info("Obteniendo todas las notificaciones automaticas")
    params = {}
    if "id" in request.args:
        params.update({"id": request.args["id"]})

    response = find_auto_notifications(**params)
    return {"items": response}, 200


@app.route("/contenidos/notificaciones_automaticas", methods=["PUT"])
@check_permission(PermissionEnum.UPDATE, ModuleEnum.MANAGEMENT)
@use_args(AutoNotificationSchema(update=True), location="json")
@use_args(SecurityCredentials(), location="headers")
@audit.web_audit(seccion="/contenidos/notificaciones_automaticas")
def update_automatic_notification(notification, headers):
    """
    Servicio actualizar una notificacion automatica del modulo Contenidos
    """
    logger.info("Actualizando notificacion automatica")

    id_notification = upsert_automatic_notifications(notification, headers, update=True)
    return {"message": "Registro actualizado exitosamente", "id": id_notification}, 200


@app.route("/contenidos/notificaciones_automaticas", methods=["DELETE"])
@check_permission(PermissionEnum.DELETE, ModuleEnum.MANAGEMENT)
@use_args({"id": fields.Int(required=True)}, location="query")
@audit.web_audit(seccion="/contenidos/notificaciones_automaticas")
def delete_automatic_notification_proxy(querystr):
    """
    Servicio eliminar una notificacion automatica del modulo Contenidos
    """
    logger.info("Eliminando notificacion automatica")
    id_notification = querystr["id"]

    delete_automatic_notification(id_notification)

    return {"message": MSG_SUCCESFUL_DELETE}, 200


#######################################

### Envio de notificaciones automaticas
### Se reciben peticiones desde los servicios que generen las notificaciones

#######################################

"""
@app.route('/contenidos/auto_notification', methods=['POST'])
@use_args(SendAutomaticNotificationSchema(), location="json")
@audit.web_audit(seccion='/contenidos/automatic_notification')
def send_auto_notification(send_notification_data):

    #API to interact with the automatic notification service.

    logger.info("Enviando notificacion automatica")
    logger.info(f"Buscanto template por id: {send_notification_data['notificationId']}")
    desired_auto_notification = find_auto_notifications(id=send_notification_data['notificationId'])[0]

    subject = str(desired_auto_notification['subject']).format(**send_notification_data['subjectParameters'])
    # Bloque comentado. La comparación viva está en es_produccion().
    if not es_produccion():
        subject += ' - DEVEL'
    notification = Notification(
        subject=subject,
        body=str(desired_auto_notification['body']).format(**send_notification_data['bodyParameters']),
    )
    to = [os.getenv('DEFAULT_NOTIFICATION_EMAIL')]
    recipients = send_notification_data['recipients']
    if send_notification_data['notificationId'] in [1,2]:
        # Se solicita enviar como 'to' a los receptores de las notificaciones
        # con id 1 y 2
        to = send_notification_data['recipients']
        recipients = []
    # Notification service
    notification_service = DGDEmailNotificationService(notification_encryptor=Base64NotificationEncryptor())
    notification_service.send_notification(
        to=to,
        recipients=recipients,
        notification=notification,
    )
    return {'message': 'La notificación fue enviada con éxito!'}, 200
"""

"""
####   SECCION AYUDA     ####
Recursos:
    - preguntas frecuentes
    - manuales
    - mesa de ayuda
"""


@app.route("/ayuda/preguntas_frecuentes", methods=["GET"])
@check_permission(PermissionEnum.READ_ALL, (ModuleEnum.MANAGEMENT, ModuleEnum.HELP))
def get_all_faq():
    """
    Servicio obtener una o todas las preguntas frecuentes del modulo Ayuda
    """
    logger.info("Obteniendo todas las preguntas frecuentes")
    params = {}

    if "id" in request.args:
        params.update({"id": request.args["id"]})

    response = get_faq(**params)
    return {"items": response}, 200


@app.route("/ayuda/manuales", methods=["GET"])
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.HELP)
def get_all_manuals():
    """
    Servicio obtener una o todos los manuales del modulo Ayuda
    """
    logger.info("Obteniendo todos los manuales")
    params = {}

    if "id" in request.args:
        params.update({"id": request.args["id"]})

    response = get_manuals(**params)
    return {"items": response}, 200


@app.route("/ayuda/mesa_ayuda", methods=["GET"])
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.HELP)
def get_all_help_docs():
    """
    Servicio obtener todos las ayudas del modulo Ayuda
    """
    logger.info("Obteniendo todas las ayuda")

    response = get_help_desk()
    return {"items": response}, 200


def create_app():
    """
    Esta función se usa solo para entorno productivo. No eliminar por que
    es llamada por el servicio waitress.
    """
    return app


# Preguntas frecuentes
@app.route("/ayuda/preguntas_frecuentes/<id>", methods=["GET"])
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT)
def get_preguntas_frecuentes(id=None):
    """
    Servicio get de preguntas frecuentes
    """
    logger.info("Proceso de get de preguntas frecuentes según método http")
    response = obtener_faq(id)
    if response["data"] is None:
        return response, 409
    return response, 200


@app.route("/ayuda/preguntas_frecuentes", methods=["POST"])
@check_permission(PermissionEnum.CREATE, ModuleEnum.MANAGEMENT)
@use_args(FaqSchema(), location="json")
def post_preguntas_frecuentes(args):
    """
    Servicio post de preguntas frecuentes
    """
    logger.info("Proceso de post de preguntas frecuentes según método http")
    body_request = request.get_json(silent=True) or None
    response = insertar_faq(**body_request)
    if response["data"] is None:
        return response, 409
    return response, 201


@app.route("/ayuda/preguntas_frecuentes", methods=["PATCH"])
@check_permission(PermissionEnum.UPDATE, ModuleEnum.MANAGEMENT)
def patch_preguntas_frecuentes_orden():
    """
    Servicio patch de preguntas frecuentes
    """
    logger.info("Proceso de post de preguntas frecuentes según método http")
    body_request = request.get_json(silent=True) or None
    response = actualizar_orden_faq(body_request)
    if response["data"] is None:
        return response, 409
    return response, 201


@app.route("/ayuda/preguntas_frecuentes/<id>", methods=["PATCH"])
@check_permission(PermissionEnum.UPDATE, ModuleEnum.MANAGEMENT)
@use_args(FaqSchema(), location="json")
def patch_preguntas_frecuentes(args, id=None):
    """
    Servicio get de preguntas frecuentes
    """
    logger.info("Proceso de patch de preguntas frecuentes según método http")
    body_request = request.get_json(silent=True) or None
    response = actualizar_faq(id, **body_request)
    if response["data"] is None:
        return response, 409
    return response, 200


@app.route("/ayuda/preguntas_frecuentes/<id>", methods=["DELETE"])
@check_permission(PermissionEnum.DELETE, ModuleEnum.MANAGEMENT)
def delete_preguntas_frecuentes(id=None):
    """
    Servicio get de preguntas frecuentes
    """
    logger.info("Proceso de patch de preguntas frecuentes según método http")
    response = eliminar_faq(id)
    if response["data"] is None:
        return response, 409
    return response, 200


@app.route("/contenidos/diagnostico", methods=["GET"])
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT)
def get_brechas_recomendaciones():
    """
    Servicio get de brechas_recomendaciones
    """
    logger.info("Proceso de get de brechas recomendaciones")
    response = obtener_recomendaciones()
    if response.get("data", None) is None:
        return response, 409
    return response, 200


@app.route("/contenidos/diagnostico/<id>", methods=["GET"])
@check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT)
def get_brechas_recomendaciones_by_id(id=None):

    logger.info("Proceso de get de brechas recomendaciones")
    response = obtener_recomendaciones(id)
    if response.get("data", None) is None:
        return response, 409
    return response, 200


@app.route("/contenidos/diagnostico/<id>", methods=["PATCH"])
@check_permission(PermissionEnum.UPDATE, ModuleEnum.MANAGEMENT)
@use_args(BrechaRecomendacionSchema(), location="json")
def update_brechas_recomendaciones(args, id):
    """
    Servicio get de brechas_recomendaciones
    """
    logger.info("Proceso de actualizacion de brechas recomendaciones")
    # body_request = request.get_json(silent=True) or None
    response = update_brechas_recomendacion(id, **args)
    if response.get("data", None) is None:
        return response, 409
    return response, 200
