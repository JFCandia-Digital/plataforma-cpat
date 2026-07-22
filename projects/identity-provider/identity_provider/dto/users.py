from marshmallow import Schema, fields, post_load, validates, ValidationError
import re

from models import UserModel


class UserSchema(Schema):
    id = fields.Int(dump_only=True)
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

    @validates("email")
    def validates_email(self, value):
        if not re.match("[^@]+@[^@]+\.[^@]+", value):
            raise ValidationError("Invalid email format")

    @post_load
    def make_user(self, data, **kwargs):
        return UserModel(**data)
