from marshmallow import Schema, fields


class ResourceSchema(Schema):
    id = fields.UUID(dump_only=True)
    name = fields.Str(required=True)
    active = fields.Boolean()
    created_at = fields.DateTime(dump_only=True)
    update_at = fields.DateTime(dump_only=True)
    deleted_at = fields.DateTime(dump_only=True)
