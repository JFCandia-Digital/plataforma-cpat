from marshmallow import fields, INCLUDE
from .base import BaseModelSchema

class ResponsesSchema(BaseModelSchema):
    class Meta:
        model = "ResponsesModel"
        unknown = INCLUDE

    question_id = fields.UUID()
    oae_id = fields.UUID()
    item_id = fields.UUID()
    meta_data = fields.Dict(allow_none=True)
    index_question = fields.Integer(allow_none=True)
    weighing = fields.Integer(allow_none=True)
