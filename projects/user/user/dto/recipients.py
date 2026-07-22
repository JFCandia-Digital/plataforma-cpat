from marshmallow import Schema, fields


class RecipientsSchema(Schema):
    id = fields.UUID(required=True)
    user_id = fields.UUID(required=True)
    notification_id = fields.UUID(required=True)
    active = fields.Boolean()
    deleted_at = fields.DateTime(dump_only=True)