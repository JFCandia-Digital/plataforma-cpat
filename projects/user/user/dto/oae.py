from marshmallow import Schema, fields


class OAESchema(Schema):
    id = fields.UUID(dump_only=True)
    active = fields.Boolean()
    created_at = fields.DateTime(dump_only=True)
    update_at = fields.DateTime(dump_only=True)
    deleted_at = fields.DateTime(dump_only=True)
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
    roles = fields.Nested("RoleSchema", many=True, dump_only=True)
