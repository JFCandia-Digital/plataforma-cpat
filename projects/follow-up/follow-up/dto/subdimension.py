from marshmallow import fields
from .base import BaseModelSchema


class SubdimensionSchema(BaseModelSchema):
    id = fields.UUID(required=True)
    instrument_id = fields.UUID(required=True)
    name = fields.Str(required=True)
    description = fields.Str(required=False, allow_none=True)
    threshold_1 = fields.Int(required=False, allow_none=True)
    threshold_2 = fields.Int(required=False, allow_none=True)
    threshold_3 = fields.Int(required=False, allow_none=True)
    threshold_4 = fields.Int(required=False, allow_none=True)
    sequence    = fields.Int(required=False, allow_none=True)
    label       = fields.Str(required=False, allow_none=True)
    weighter    = fields.Str(required=False, allow_none=True)

