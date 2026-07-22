from marshmallow import fields
from .base import BaseModelSchema

class OaeImplementationProgressSchema(BaseModelSchema):
    id           = fields.UUID(required=True)
    oae_id       = fields.UUID(required=True)
    progress     = fields.Str(required=False, allow_none=True)
    difficulties = fields.Str(required=False, allow_none=True)
    aspects      = fields.Str(required=False, allow_none=True)
    observations = fields.Str(required=False, allow_none=True)
    percentage   = fields.Int(required=False, allow_none=True)

