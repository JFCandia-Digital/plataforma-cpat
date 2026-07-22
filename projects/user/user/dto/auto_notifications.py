from marshmallow import Schema, fields


class AutoNotificationSchema(Schema):
    id = fields.UUID(required=True)
    subject = fields.Str(required=True)
    body = fields.Str(required=True)
    updated_by = fields.UUID(required=True)
    active = fields.Boolean()
    law_id = fields.UUID(required=False, allow_none=True)
    deleted_at = fields.DateTime(dump_only=True)
    label = fields.Str(required=False, allow_none=True)


