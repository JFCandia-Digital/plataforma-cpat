from marshmallow import fields
from .base import BaseModelSchema


class SubdimensionScoreOaeSchema(BaseModelSchema):
    id               = fields.UUID(required=True)
    subdimension_id  = fields.UUID(required=True)
    oae_id           = fields.UUID(required=True)
    prioritized      = fields.Bool(required=True)
    score_max        = fields.Int(required=False, allow_none=True)
    score_oae        = fields.Int(required=False, allow_none=True)
    score_weighing   = fields.Str(required=False, allow_none=True)
    score_level      = fields.Str(required=False, allow_none=True)
    score_percentage = fields.Decimal(required=False, allow_none=True, as_string=True)
    score_detail     = fields.Dict(required=False, allow_none=True)
    not_applicable   = fields.Bool(required=False, load_default=False)
    year_prioritization = fields.Int(required=False, allow_none=True)
    old_prioritization  =  fields.Bool(required=True)

