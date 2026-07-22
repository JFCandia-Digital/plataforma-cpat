from marshmallow import fields
from .base import BaseModelSchema


class PlanCatalogSchema(BaseModelSchema):
    id = fields.UUID(required=True)
    des_table = fields.Str(required=True)
    id_table = fields.Integer(required=True)
    cod_table = fields.Integer(required=True)
    rel_table = fields.Integer(required=True)
    sequence = fields.Integer(required=False, allow_none=True)
