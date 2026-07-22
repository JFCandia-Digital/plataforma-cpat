from marshmallow import Schema, fields


class AuthorizerCheckSchema(Schema):
    resource = fields.String(required=True)
    permission = fields.String(required=True)
