from marshmallow import fields
from .base import BaseModelSchema

class OaeObjetiveSchema(BaseModelSchema):
    id = fields.UUID(required=True)
    oae_id = fields.UUID(required=True)
    objetive = fields.Str(required=False)
    percentage = fields.Integer(required=False)



