from marshmallow import Schema, fields

class ReportProfileSchema(Schema):
    id         = fields.UUID(required=True)
    report_id  = fields.UUID(required=True)
    role_id    = fields.UUID(allow_none=True)
    law_id     = fields.UUID(allow_none=True)
    active     = fields.Boolean()
    created_at = fields.DateTime(required=True)
    update_at  = fields.DateTime(required=True)
    deleted_at = fields.DateTime(allow_none=True, dump_only=True)


