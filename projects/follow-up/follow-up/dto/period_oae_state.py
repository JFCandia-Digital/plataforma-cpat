from marshmallow import fields, INCLUDE
from .base import BaseModelSchema

class PeriodOaeStateSchema(BaseModelSchema):
    class Meta:
        model = "PeriodOaeStateModel"
        unknown = INCLUDE

    id = fields.Int(dump_only=True)
    name = fields.Str(required=True)
    active = fields.Boolean(allow_none=True)
    created_at = fields.DateTime(dump_only=True)
    update_at = fields.DateTime(dump_only=True)
    deleted_at = fields.DateTime(allow_none=True, dump_only=True)
