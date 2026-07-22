from marshmallow import fields
from .base import BaseModelSchema


class DimensionSchema(BaseModelSchema):
    id = fields.UUID(required=True)
    law_id = fields.UUID(required=True)
    name = fields.Str(required=True)
    description = fields.Str(allow_none=True)
    label = fields.Str(required=True)
    sequence = fields.Int(allow_none=True)

