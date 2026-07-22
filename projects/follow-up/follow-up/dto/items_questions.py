from marshmallow import fields, EXCLUDE

from .base import BaseModelSchema


class ItemsQuestionsSchema(BaseModelSchema):
    class Meta:
        model = "ItemsQuestionsModel"
        unknown = EXCLUDE

    item_id = fields.UUID()
    question_id = fields.UUID()
