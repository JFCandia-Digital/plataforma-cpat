from marshmallow import Schema, fields


class PermissionSchema(Schema):
    id = fields.UUID(dump_only=True)
    action = fields.Str(required=True)
    resource_id = fields.Str(required=True)
    active = fields.Boolean()
    created_at = fields.DateTime(dump_only=True)
    update_at = fields.DateTime(dump_only=True)
    deleted_at = fields.DateTime(dump_only=True)
