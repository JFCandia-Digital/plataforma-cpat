from marshmallow import fields
from .base import BaseModelSchema


class InitiativeCatalogSchema(BaseModelSchema):
    id = fields.UUID(required=True)
    subdimension_id = fields.UUID(required=True)
    label = fields.Str(required=False,allow_none=True)
    name = fields.Str(required=True)
    description = fields.Str(required=False, allow_none=True)
    gap = fields.Str(required=False, allow_none=True)
    process_indicator = fields.Str(required=False, allow_none=True)
    impact_indicator = fields.Str(required=False, allow_none=True)
    objetive = fields.Str(required=False, allow_none=True)
    level = fields.Str(required=False, allow_none=True)
