from marshmallow import Schema, fields

class JobErrorSchema(Schema):
    id         = fields.UUID(required=True)
    period_id  = fields.UUID(required=True)
    error      = fields.Str(required=True)
    