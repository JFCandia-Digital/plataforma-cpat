from marshmallow import Schema, fields, validate, ValidationError


class ValidateQuestion(Schema):
    """
    Clase para validar las columnas y los tipos de datos del body
    cuando el metodo es PUT
    """

    pregunta = fields.Str(required=True, validate=validate.Length(min=1, max=150))
    tooltip_descripcion = fields.Str(required=True, allow_none=True, validate=validate.Length(max=500))
    descripcion_api = fields.Str(required=True, allow_none=True, validate=validate.Length(max=1500))
    activo = fields.Bool(required=True)
