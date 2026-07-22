from marshmallow import fields
from .base import BaseModelSchema


class ActivityCatalogSchema(BaseModelSchema):
    id             = fields.UUID(required=True)
    initiative_id  = fields.UUID(required=True)
    label          = fields.Str(required=False, allow_none=True)
    name           = fields.Str(required=True)
    description    = fields.Str(required=False, allow_none=True)
    type_id        = fields.Integer(required=False, allow_none=True)
    sequence       = fields.Integer(required=False, allow_none=True)
    parent_id      = fields.Str(required=False, allow_none=True)
    type_milestone = fields.Str(required=False, allow_none=True)



