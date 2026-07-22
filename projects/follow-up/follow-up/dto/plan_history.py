from marshmallow import Schema, fields

class PlanHistorySchema(Schema):
    id             = fields.UUID(required=True)
    law_id         = fields.UUID(required=True)
    period_id      = fields.UUID(required=True)
    oae_id         = fields.UUID(required=True)
    law_name       = fields.Str(required=True)
    period_name    = fields.Str(required=True)
    oae_code       = fields.Str(required=True)
    oae_name       = fields.Str(required=True)
    anio           = fields.Int(required=True)
    period_sent_at = fields.DateTime(allow_none=True)
    plan_metadata  = fields.Dict(allow_none=True)
    score_oae      = fields.Dict(allow_none=True)
    active         = fields.Boolean(allow_none=True)
    deleted_at     = fields.DateTime(allow_none=True)
    created_at     = fields.DateTime(required=True)
    update_at      = fields.DateTime(required=True)
