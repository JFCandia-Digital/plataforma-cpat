from marshmallow import Schema, fields


class BaseModelSchema(Schema):
    id = fields.UUID(dump_only=True)
    active = fields.Boolean()
    created_at = fields.DateTime(dump_only=True)
    update_at = fields.DateTime(dump_only=True)
    deleted_at = fields.DateTime(dump_only=True)
