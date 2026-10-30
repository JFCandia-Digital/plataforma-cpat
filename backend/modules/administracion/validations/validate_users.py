from marshmallow import Schema, fields, validate, ValidationError


class RutLenValidator(validate.Validator):
    """
    Valida que la fecha de inicio no sea anterior a este momento
    """

    def __call__(self, value):
        if value < 999999 or value > 100000000:
            raise ValidationError("El rut debe tener 7 u 8 dígitos.")


class ValidateQueryStringUsers(Schema):
    """
    Clase para aceptar los criterios de busqueda que enviara el front
    """

    rut = fields.Int(required=False)
    perfil_id = fields.Int(required=False)
    oae_id = fields.Int(required=False)


class ValidateCreateUsers(Schema):
    """
    Clase para validar las columnas y los tipos de datos del body
    cuando el metodo es POST
    """

    rut = fields.Int(required=True, validate=RutLenValidator())
    digito_verificador = fields.Str(required=True, validate=validate.Length(min=1, max=1))
    nombres = fields.Str(required=True)
    apellidos = fields.Str(required=True)
    correo = fields.Email(required=True)
    estado = fields.Bool(required=True)
    perfil_id = fields.Int(required=True)
    oae_id = fields.Int(required=True)


class ValidateModUsers(Schema):
    """
    Clase para validar las columnas y los tipos de datos del body
    cuando el metodo es PUT
    """

    nombres = fields.Str(required=True)
    apellidos = fields.Str(required=True)
    correo = fields.Email(required=True)
    estado = fields.Bool(required=True)
    perfil_id = fields.Int(required=True)


class ValidateModUserProfile(Schema):
    """
    Clase para validar las columnas y los tipos de datos del body
    cuando el metodo es PATCH
    """

    oae_id = fields.Int(required=True)
    perfil_id = fields.Int(required=True)
    a_perfil_id = fields.Int(required=True)


class ValidateDeleteUser(Schema):
    """
    Clase para validar que se envie en query string params la
    institucion y el perfil cuando el metodo es DELETE
    """

    oae_id = fields.Int(required=True)
    perfil_id = fields.Int(required=True)
