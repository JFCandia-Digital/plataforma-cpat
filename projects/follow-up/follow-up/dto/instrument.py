from marshmallow import fields
from .base import BaseModelSchema


class InstrumentSchema(BaseModelSchema):
    id = fields.UUID(required=True)
    dimension_id = fields.UUID(required=True)
    name = fields.Str(required=True)
    description = fields.Str(allow_none=True)
    label = fields.Str(allow_none=True)
    sequence = fields.Int(allow_none=True)

