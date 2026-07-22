from marshmallow import fields
from .base import BaseModelSchema

class GeneratedFileSchema(BaseModelSchema):
    id         = fields.UUID(required=True)
    oae_id     = fields.UUID(required=True)
    period_id  = fields.UUID(required=True)
    type_file  = fields.Str(required=True)
    name       = fields.Str(required=True)
    stage      = fields.Str(required=True)

