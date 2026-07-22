from marshmallow import Schema, fields

class ReportSchema(Schema):
    id          = fields.UUID(required=True)
    label       = fields.Str(required=True)
    name        = fields.Str(required=True)
    description = fields.Str(allow_none=True)
    filters     = fields.Dict(allow_none=True)
    extension   = fields.Dict(allow_none=True)
    sequence    = fields.Int(allow_none=True)
    file_name   = fields.Str(allow_none=True)
    active      = fields.Boolean(allow_none=True)
    created_at  = fields.DateTime(required=True)
    update_at   = fields.DateTime(required=True)
    deleted_at  = fields.DateTime(allow_none=True)



