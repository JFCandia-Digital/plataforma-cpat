from marshmallow import Schema, fields

class FormHistorySchema(Schema):
    id             = fields.UUID(required=True)
    law_id         = fields.UUID(required=True)
    period_id      = fields.UUID(required=True)
    oae_id         = fields.UUID(required=True)
    law_name       = fields.Str(required=True)
    period_name    = fields.Str(required=True)
    oae_code       = fields.Str(required=True)
    oae_name       = fields.Str(required=True)
    period_sent_at = fields.DateTime(allow_none=True)
    form_id        = fields.UUID(allow_none=True)
    law_metadata   = fields.Dict(allow_none=True)
    form_metadata  = fields.Dict(allow_none=True)
    active         = fields.Boolean(allow_none=True)
    deleted_at     = fields.DateTime(allow_none=True)
    created_at     = fields.DateTime(required=True)
    update_at      = fields.DateTime(required=True)