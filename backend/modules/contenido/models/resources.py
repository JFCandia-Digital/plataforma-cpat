import logging

from marshmallow import (
    Schema,
    fields,
    validates_schema,
    ValidationError,
    EXCLUDE,
    pre_load,
)


class HelpDoc(Schema):
    """
    Enunciados e instrucciones CPAT presentes en diferentes modulos y secciones.
    Columnas cpat.doc_ayuda: module, section, title, is_active, content, last_update, updated_by.
    El SPA de newinstruction manda titulo/contenido/pagina; se aliasan aquí.
    """

    class Meta:
        unknown = EXCLUDE

    id = fields.Int()
    module = fields.Str(required=False, load_default="ayuda")
    section = fields.Str(required=False, load_default="")
    title = fields.Str(required=True)
    is_active = fields.Boolean(required=False, load_default=True)
    content = fields.Raw(required=True)
    last_update = fields.String(required=False)
    updated_by = fields.Int(required=False)

    @pre_load
    def alias_front(self, data, **kwargs):
        if not isinstance(data, dict):
            return data
        out = dict(data)
        if not out.get("title") and out.get("titulo"):
            out["title"] = out["titulo"]
        if "content" not in out and "contenido" in out:
            out["content"] = out["contenido"]
        if not out.get("section") and out.get("pagina") is not None:
            out["section"] = str(out["pagina"])
        out.setdefault("module", "ayuda")
        return out


class SecurityCredentials(Schema):
    rut = fields.Int(required=True, error_messages={"required": "El campo es obligatorio dentro del request header"})
    oae = fields.Int(required=True, error_messages={"required": "El header que identifica al usuario es obligatorio"})
    perfil = fields.Int(
        required=True, error_messages={"required": "El header que identifica el perfil del usuario es obligatorio"}
    )


#'document_type',
DOCUMENT_REQUIERED_FIELDS = ["doc_description", "publication_date"]


class Documento(Schema):
    """
    Clase para validar los parametros enviados en el servicio de carga de archivos
    """

    id = fields.UUID(required=False)  # false para caso creacion documento
    creado_por = fields.Int(required=False, dump_default=1)
    fecha_creacion = fields.String(required=False)
    fecha_actualizacion = fields.String(required=False)
    modificado_por = fields.Int(required=False)
    document_location = fields.String(required=False)
    doc_title = fields.String(required=False)
    doc_description = fields.String(required=True)
    document_type = fields.String(required=False)
    publication_date = fields.String(required=True)
    document_size_mb = fields.Int(required=True)
    title = fields.String(required=True)
    doc_type = fields.Integer(required=False)
    url_resource = fields.String(required=False)
    subida_archivo = fields.Boolean(required=False)

    def __init__(self, update=False):
        super().__init__()
        self.update = update

    @validates_schema
    def validate_required(self, data, **kwargs):
        logging.info(data)
        if self.update:  # update debe ser obligatorio.
            if "id" not in data:
                raise ValidationError("El campo ID de documento es obligatorio para realizar update")
        else:
            errors = {}
            for fname in DOCUMENT_REQUIERED_FIELDS:
                if fname not in data or data[fname] == "":
                    errors[fname] = f"Campo {fname} es obligatorio"
            if errors:
                raise ValidationError(errors)


class RecipientSchema(Schema):
    rut = fields.Integer(required=True)
    nombres = fields.String(required=True)
    correo = fields.String(required=True)


NOTIFICATION_REQUIRED_FIELDS = [
    "subject",
    "recipients",
    "body",
    "from_id",
    "send_date",
    "is_active",
    "notification_level",
    "profiles",
]


class NotificationSchema(Schema):
    """
    Templates de correo.
    Campos obligatorios:
    - subject: str
    - recipients: array[RecipientSchema]
    - notification_body: str
    - from_id: int
    """

    id = fields.String(required=False)  # false para caso creacion
    subject = fields.String(required=True)  # -> llevar valicaciones a swagger tambien
    recipients = fields.List(fields.Nested(RecipientSchema), required=True)
    body = fields.String(required=True)
    from_id = fields.Int(required=True)
    template_id = fields.Int(required=False)
    created_date = fields.String(required=False)
    send_date = fields.String(required=False)
    updated_by = fields.Int(required=False)
    updated_date = fields.String(required=False)
    is_active = fields.Boolean(required=False, default=True)
    notification_level = fields.Int(required=True, default=2)
    profiles = fields.String(required=True)
    status = fields.Int(required=False, allow_none=True)
    notification_msg = fields.String(required=False, allow_none=True)

    def __init__(self, update=False):
        super().__init__()
        self.update = update

    @validates_schema
    def validate_required(self, data, **kwargs):
        logging.info(data)
        if self.update:  # update debe ser obligatorio.
            if "id" not in data:
                raise ValidationError(
                    "El campo ID de notificacion es obligatorio para realizar update/enviar una notificacion"
                )
        else:
            errors = {}
            for fname in NOTIFICATION_REQUIRED_FIELDS:
                if fname not in data or data[fname] == "":
                    errors[fname] = f"Campo {fname} es obligatorio"
            if errors:
                raise ValidationError(errors)


class SendNotificationSchema(Schema):
    body = fields.String(required=True)
    recipients = fields.List(fields.String, required=True)
    subject = fields.String(required=True)


class SendAutomaticNotificationSchema(Schema):
    """
    Scheme to process information regarding the sending of automatic
    notifications.
    """

    body_parameters = fields.Dict(required=True, data_key="bodyParameters")
    notification_id = fields.Int(required=True, data_key="notificationId")
    recipients = fields.List(fields.String, required=True)
    subject_parameters = fields.Dict(required=True, data_key="subjectParameters")


AUTOMATIC_NOTIFICATION_REQUIERED_FIELDS = ["subject", "body", "is_active"]


class AutoNotificationSchema(Schema):
    """
    Templates de correo.
    Define el contenido de la notificacion automatica.
    Campos obligatorios:
    - subject: str
    - notification_body: str
    """

    id = fields.Int(required=False)  # false para caso creacion
    subject = fields.String(required=True, validate=lambda s: 3 <= len(s) <= 255)
    body = fields.String(required=True, validate=lambda s: 3 <= len(s) <= 1300)
    template_id = fields.Int(required=False, dump_default=1)  # TODO implement templates
    created_date = fields.String(required=False)
    send_date = fields.String(required=False)
    updated_by = fields.Int(required=False)
    updated_date = fields.String(required=False)
    is_active = fields.Boolean(required=True)

    def __init__(self, update=False):
        super().__init__()
        self.update = update

    @validates_schema
    def validate_required(self, data, **kwargs):
        logging.info(data)
        if self.update:  # update debe ser obligatorio.
            if "id" not in data:
                raise ValidationError("El campo ID de notificacion es obligatorio para realizar update")
        else:
            errors = {}
            for fname in AUTOMATIC_NOTIFICATION_REQUIERED_FIELDS:
                if fname not in data or data[fname] == "":
                    errors[fname] = f"Campo {fname} es obligatorio"
            if errors:
                raise ValidationError(errors)


class PreguntasHabilitadas(Schema):
    """
    Validacion de preguntas habilitadas
    """

    periodo_id = fields.Integer(required=True, allow_none=True)
    periodo_abierto = fields.Boolean(required=True)
    preguntas_habilitadas = fields.List(fields.Integer())

    class Meta:
        unknown = EXCLUDE


class FaqSchema(Schema):
    """
    Schema para preguntas frecuentes
    """

    id = fields.Int(required=False, missing=None)
    question = fields.String(required=True, validate=lambda s: 3 <= len(s) <= 255)
    answer = fields.String(required=True, validate=lambda s: 3 <= len(s) <= 1300)
    is_active = fields.Boolean(required=False, default=True)


class BrechaRecomendacionSchema(Schema):
    """
    Schema para preguntas frecuentes
    """

    id = fields.Int(required=False, missing=None)
    label = fields.String(required=True)
    estandar = fields.String(required=True)
    recomendacion = fields.String(required=True)
