from marshmallow import Schema, fields, validate, ValidationError


class ExtensionValidator(validate.Validator):
    """
    Valida que la extension del archivo sea .xlsx
    """

    def __call__(self, value):
        if value.split(".")[-1] != "xlsx":
            raise ValidationError('La extension del archivo no es "xlsx".')


class ValidateBulkLoad(Schema):
    """
    Clase para validar los tipos de datos del body
    cuando el metodo es POST
    """

    archivo = fields.Str(required=True, validate=ExtensionValidator())


class ValidateBulkLoadPA(Schema):
    """
    Clase para validar los tipos de datos del body
    cuando el metodo es POST
    """

    archivo = fields.Str(required=True, validate=ExtensionValidator())
    oae_id = fields.Int(required=True)
