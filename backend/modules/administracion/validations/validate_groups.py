from marshmallow import Schema, fields


class ValidateGroup(Schema):
    """
    Clase para validar los datos cuando se hace una peticion
    al servicio de grupos
    """

    rut = fields.Int(required=True)
    perfil_id = fields.Int(required=False)
