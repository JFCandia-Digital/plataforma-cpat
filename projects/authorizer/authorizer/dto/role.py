from marshmallow import Schema, fields, INCLUDE
from .permission import PermissionSchema


class RoleSchema(Schema):
    class Meta:
        model = "RoleModel"
        unknown = INCLUDE

    id = fields.UUID(dump_only=True)
    displayName = fields.Str(required=True)
    name = fields.Str(required=True)
    active = fields.Boolean()
    permissions = fields.Nested(PermissionSchema, many=True, dump_only=True)
    created_at = fields.DateTime(dump_only=True)
    update_at = fields.DateTime(dump_only=True)
    deleted_at = fields.DateTime(dump_only=True)
