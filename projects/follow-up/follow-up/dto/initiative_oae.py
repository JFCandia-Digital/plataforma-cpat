from marshmallow import fields
from .base import BaseModelSchema


class InitiativeOaeSchema(BaseModelSchema):
    id                  = fields.UUID(required=True)
    subdimension_id     = fields.UUID(required=True)
    initiative_id       = fields.UUID(required=True)
    oae_id              = fields.UUID(required=True)
    label               = fields.Str(required=False, allow_none=True)
    name                = fields.Str(required=True)
    description         = fields.Str(required=False, allow_none=True)
    gap                 = fields.Str(required=False, allow_none=True)
    objetive            = fields.Str(required=False, allow_none=True)
    responsible_area_id = fields.Str(required=False, allow_none=True)
    cost_id             = fields.Str(required=False, allow_none=True)
    process_indicator   = fields.Str(required=False, allow_none=True)
    impact_indicator    = fields.Str(required=False, allow_none=True)
    evaltic_code        = fields.Str(required=False, allow_none=True)
    observation         = fields.Str(required=False, allow_none=True)
    completed           = fields.Bool(required=False, allow_none=True)
    completed_single    = fields.Bool(required=False, allow_none=True)
