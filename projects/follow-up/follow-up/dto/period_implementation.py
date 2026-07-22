from marshmallow import fields
from .base import BaseModelSchema

class PeriodImplementationSchema(BaseModelSchema):
    id = fields.UUID(required=True)
    oae_id = fields.UUID(required=True)
    period_oae_id = fields.UUID(required=True)
    period_oae_state_id = fields.Int(required=True, default=5)
    sent_at = fields.DateTime(allow_none=True)
