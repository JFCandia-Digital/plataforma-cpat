from marshmallow import fields

from .base import BaseModelSchema


class OaeSchema(BaseModelSchema):
    codigo_oae = fields.Str(required=True)
    codigo = fields.Str(required=True)
    grupo_institucion = fields.Str(required=False)
    descripcion = fields.Str(required=True)
    fecha_inicio = fields.Str(required=True)
    fecha_fin = fields.Str(required=True)
    id_codificacion = fields.Integer(required=True)
    info_extra = fields.Dict(required=False)
    padre = fields.Integer(required=True)
    id_codigo_padre_jerarquico = fields.Integer(required=True)
    secuencia = fields.Integer(required=True)
    fecha_cambio = fields.Str(required=True)
    identificador = fields.Str(required=True)
    vigente = fields.Boolean(required=True)
