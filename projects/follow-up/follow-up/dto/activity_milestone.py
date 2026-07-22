from marshmallow import fields
from .base import BaseModelSchema


class ActivityMilestoneSchema(BaseModelSchema):
    id                = fields.UUID(required=True)
    initiative_oae_id = fields.UUID(required=True)
    name              = fields.Str(required=True)
    description       = fields.Str(allow_none=True)
    start_date        = fields.DateTime(required=False)
    end_date          = fields.DateTime(required=False)
    observation       = fields.Str(required=False, allow_none=True)
    label             = fields.Str(required=False, allow_none=True)
    sequence          = fields.Int(required=False, allow_none=True)
    type_id           = fields.Int(required=True)
    predefined        = fields.Bool(required=True)
    parent_id         = fields.Str(allow_none=True)
    type_milestone    = fields.Str(allow_none=True)
    updated_by        = fields.Dict(allow_none=True)
    response          = fields.Dict(allow_none=True)
    completed         = fields.Boolean(allow_none=True)
    not_applicable    = fields.Boolean(allow_none=True)
    postponed         = fields.Boolean(allow_none=True)
    prev_mil_date     = fields.DateTime(allow_none=True)


