from marshmallow import Schema, fields


class ValidateModProfiles(Schema):
    """
    Clase para validar las columnas y los tipos de datos del body
    cuando el metodo es PUT
    """

    modulo_id = fields.Int(required=True)
    ver = fields.Bool(required=True, allow_none=True)
    agregar = fields.Bool(required=True, allow_none=True)
    editar = fields.Bool(required=True, allow_none=True)
    borrar = fields.Bool(required=True, allow_none=True)
    eliminar = fields.Bool(required=True, allow_none=True)
    validar_enviar = fields.Bool(required=True, allow_none=True)
    descargar = fields.Bool(required=True, allow_none=True)
