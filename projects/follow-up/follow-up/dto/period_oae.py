from marshmallow import fields, INCLUDE
from .base import BaseModelSchema

class PeriodOaeSchema(BaseModelSchema):
    class Meta:
        model = "PeriodOaeModel"
        unknown = INCLUDE

    id = fields.UUID(dump_only=True)
    oae_id = fields.UUID(required=True)
    period_id = fields.UUID(required=True)
    period_oae_state_id = fields.Int(required=True, default=5)
    sent_at = fields.DateTime(allow_none=True)
    created_at = fields.DateTime(dump_only=True)
    update_at = fields.DateTime(dump_only=True)

    period = fields.Nested("PeriodSchema", dump_only=True, exclude=("initiatives",))
    oae = fields.Nested("OaeSchema", dump_only=True)

