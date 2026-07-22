from marshmallow import fields, INCLUDE

from .base import BaseModelSchema


class SectionSchema(BaseModelSchema):

    class Meta:
        model = "SectionModel"
        unknown = INCLUDE

    name = fields.Str()
    description = fields.Str()
    form_id = fields.UUID()
    form = fields.Nested(
        "FormSchema", dump_only=True, exclude=("section", "initiative"))
    question = fields.Nested(
        "QuestionSchema", many=True, exclude=("section",))
    sequence = fields.Integer(required=False, allow_none=True)
