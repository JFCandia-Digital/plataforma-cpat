from marshmallow import fields
from .base import BaseModelSchema


class SubdimensionQuestionSchema(BaseModelSchema):
    id              = fields.UUID(required=True)
    subdimension_id = fields.UUID(required=True)
    name            = fields.Str(required=True)
    criteria        = fields.Str(required=True)
    description     = fields.Str(allow_none=True)
    question_id     = fields.Int(required=False, allow_none=True)