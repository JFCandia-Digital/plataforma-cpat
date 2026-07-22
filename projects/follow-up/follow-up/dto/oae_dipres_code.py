from marshmallow import fields
from .base import BaseModelSchema

class OaeDipresCodeSchema(BaseModelSchema):
    id            = fields.UUID(required=True)
    oae_id        = fields.UUID(required=True)
    codigo_dipres = fields.Str(required=True)
    anio          = fields.Int(required=True)



