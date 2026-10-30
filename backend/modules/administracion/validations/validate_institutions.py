from marshmallow import Schema, fields, validate


class ValidateQueryStringsInstitutions(Schema):
    """
    Clase para validar los parametros que se envian al servicio
    de instituciones cuando el metodo es GET
    """

    oae_id = fields.Int(required=False)
    tipo = fields.Str(required=False)
    descripcion = fields.Str(required=False)
    padre = fields.Int(required=False)
    vigente = fields.Bool(required=False)
    indicador_transformacion_digital = fields.Bool(required=False)
    ministerio = fields.Str(required=False, validates=validate.OneOf(["si", "no"]))


class ValidateModInstitutions(Schema):
    """
    Clase para validar los campos que se envian en el body
    """

    descripcion = fields.Str(required=False)
    indicador_transformacion_digital = fields.Bool(required=True)
