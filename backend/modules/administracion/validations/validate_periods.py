from datetime import datetime
from marshmallow import Schema, fields, validate, validates_schema, ValidationError
import pytz
from backend.modules.administracion.utils.responses_factory import ResponseFactory
from backend.modules.administracion.validations.validate_users import PERFIL_ADMINISTRADOR, _entero


class StartDateValidator(validate.Validator):
    """
    Valida que la fecha de inicio no sea anterior a este momento
    """

    def __call__(self, value):
        today = datetime.now(pytz.timezone("Chile/Continental")).strftime("%Y-%m-%d %H:%M:%S")
        if value < datetime.strptime(today, "%Y-%m-%d %H:%M:%S"):
            raise ValidationError(f"La fecha de inicio no puede ser menor a {today}.")


class ValidateCreatePeriods(Schema):
    """Body de POST /periodos = lo que manda newperiod/ProcessesForm.

    Columnas cpat.periodos: nombre, fecha_inicio, fecha_fin, habilitado (el API
    pone True), transacciones, creador (header rut), excepcion, descripcion,
    perfil_cierre (FK perfiles.id), nivel_notificacion (0 central, 1 municipios, 2 ambos).
    fechas ISO ``YYYY-MM-DDTHH:MM`` (el SPA recorta segundos).
    """

    nombre = fields.Str(required=True)
    fecha_inicio = fields.DateTime(required=True, validate=StartDateValidator())
    fecha_fin = fields.DateTime(required=True)
    transacciones = fields.Bool(required=True)
    preguntas_deshabilitadas = fields.List(fields.Int(), required=False)
    perfil_cierre = fields.Int(required=True)
    nivel_notificacion = fields.Int(required=True)
    excepcion = fields.Bool(required=True)

    @validates_schema
    def validate_upper_bound(self, data, **kwargs):
        if data["fecha_fin"] < data["fecha_inicio"]:
            raise ValidationError({"fecha_fin": "La fecha de fin no puede ser menor a la de inicio."})


class ValidateModPeriods(Schema):
    """
    Clase para validar las columnas y los tipos de datos del body
    cuando el metodo es PUT
    """

    nombre = fields.Str(required=True)
    fecha_inicio = fields.DateTime(required=True)
    fecha_fin = fields.DateTime(required=True)
    transacciones = fields.Bool(required=True)
    preguntas_deshabilitadas = fields.List(fields.Int(), required=True)
    perfil_cierre = fields.Int(required=True)
    nivel_notificacion = fields.Int(required=True)

    @validates_schema
    def validate_upper_bound(self, data, **kwargs):
        if data["fecha_fin"] < data["fecha_inicio"]:
            raise ValidationError({"fecha_fin": "La fecha de fin no puede ser menor a la de inicio."})


class ValidateModOAEPeriods(Schema):
    """
    Clase para validar las columnas y los tipos de datos del body
    cuando el metodo es PUT
    """

    estado = fields.Int(required=True, strict=True)
    habilitado = fields.Bool(required=True, strict=True)
    oae_id = fields.Int(required=True, strict=True)


class ValidatePeriodStatus(Schema):
    """
    Clase para validar las parametros que se envian como query string
    """

    oae_id = fields.Int(required=True)
    modulo = fields.Str(required=True, validate=validate.OneOf(["caracterizacion", "transacciones"]))


class ValidateComplianceStatus(Schema):
    """
    Clase para validar las parametros que se envian como query string
    """

    oae_id = fields.Int(required=True)
    modulo = fields.Str(required=True, validate=validate.OneOf(["caracterizacion", "transacciones"]))


class ValidateProcessPeriod(Schema):
    """
    Clase para validar las parametros que se envian como query string
    """

    oae_id = fields.Int(required=True)
    period_id = fields.Int(required=True)


def validar_modificacion_periodo_oae(oae_id_body, perfil_header, oae_header) -> tuple | None:
    """
    Reglas de PATCH /periodos/<period_id>/oaes. El Administrador (perfil 1) puede modificar
    el estado de cualquier institución; el resto (CTD, Autoridad, etc.) solo el de su propia
    institución.
    """
    perfil = _entero(perfil_header)
    if perfil is None:
        return ResponseFactory.forbidden("perfil", "Perfil de solicitante inválido.")
    if perfil == PERFIL_ADMINISTRADOR:
        return None
    oae = _entero(oae_header)
    if oae is None or oae != _entero(oae_id_body):
        return ResponseFactory.forbidden("oae_id", "Solo puedes modificar el estado del periodo de tu institución.")
    return None
