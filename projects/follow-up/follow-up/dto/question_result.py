from marshmallow import fields
from .base import BaseModelSchema


class QuestionResultSchema(BaseModelSchema):
    id = fields.UUID(required=True)
    question_id = fields.UUID(required=True)
    oae_id = fields.UUID(required=True)
    result = fields.Str(required=True)
    score_result = fields.Int(required=False, allow_none=True)
    result_level = fields.Str(required=False, allow_none=True)
