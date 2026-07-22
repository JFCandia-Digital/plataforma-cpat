from marshmallow import Schema, fields, validates, ValidationError, INCLUDE
import re

from models import UserModel
from .role import RoleSchema


class UserSchema(Schema):
    class Meta:
        model = UserModel
        unknown = INCLUDE

    id = fields.UUID(dump_only=True)
    rut_numero = fields.Int(required=True)
    rut_dv = fields.Str(required=True)
    email = fields.Email(required=True)
    nombres = fields.Str(required=True)
    apellido_paterno = fields.Str(required=True)
    apellido_materno = fields.Str(required=True)
    active = fields.Boolean()
    created_at = fields.DateTime(dump_only=True)
    update_at = fields.DateTime(dump_only=True)
    deleted_at = fields.DateTime(dump_only=True)
    roles = fields.Nested(RoleSchema, many=True, dump_only=True)
    oae = fields.Nested("OAESchema", many=True, dump_only=True)
    cargo = fields.Str(required=False)

    @validates("email")
    def validates_email(self, value):
        if not re.match("[^@]+@[^@]+\.[^@]+", value):
            raise ValidationError("Invalid email format")
