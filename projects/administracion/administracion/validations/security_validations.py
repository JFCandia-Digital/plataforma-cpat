from marshmallow import Schema, fields


error_message = {"required": "El campo es obligatorio dentro del request header."}

class SecurityValidations(Schema):
    """
    Clase para validar los parametros de credenciales que se envian en el header 
    """
    rut = fields.Int(required=True, error_messages=error_message)
    oae = fields.Int(required=True, error_messages=error_message)
    perfil = fields.Int(required=True, error_messages=error_message)
    

class UserSecurityValidations(Schema):
    """
    Clase para validar los parametros de credenciales que se envian en el header 
    """
    rut = fields.Int(required=True, error_messages=error_message)