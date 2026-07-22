from marshmallow import fields
from .base import BaseModelSchema


class InitiativeCompletedImplementSchema(BaseModelSchema):
    id                  = fields.UUID(required=True)
    initiative_oae_id   = fields.UUID(required=True)
    anio                = fields.Int(required=False, allow_none=True)
    completed_implement = fields.Bool(required=False, allow_none=True)
