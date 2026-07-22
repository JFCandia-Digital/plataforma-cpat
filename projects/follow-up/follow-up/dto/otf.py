from marshmallow import Schema, fields


class OtfSchema(Schema):
    title      = fields.Str(required=True)
    body       = fields.Str(required=True)
    label      = fields.Str(required=False, allow_none=True)
    stage      = fields.Integer(required=False, allow_none=True, dump_default=1)
    law_id     = fields.UUID(required=False, allow_none=True)
    updated_by = fields.UUID(required=True)




