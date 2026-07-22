from marshmallow import Schema, fields


class NotificationsSchema(Schema):
    id = fields.UUID(required=True)
    subject = fields.Str(required=True)
    body = fields.Str(required=True)
    updated_by = fields.UUID(required=True)
    profiles = fields.Str(required=True)
    active = fields.Boolean()
    law_id = fields.UUID(required=False, allow_none=True)
    deleted_at = fields.DateTime(dump_only=True)
    created_at = fields.Str(required=False)


