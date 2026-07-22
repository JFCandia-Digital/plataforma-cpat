from marshmallow import fields, INCLUDE, validates, ValidationError

from .base import BaseModelSchema


class ItemSchema(BaseModelSchema):
    class Meta:
        model = "ItemModel"
        unknown = INCLUDE

    label = fields.Str(required=True)
    value = fields.Integer(required=True)
    sequence = fields.Integer(required=False, allow_none=True)
    selected = fields.Boolean(required=False, missing=False)
    question = fields.Nested(
        "QuestionSchema", many=True, dump_only=True, exclude=("item",))
    child_load = fields.Boolean(required=False)
    child_structure = fields.Str(required=False)

    @validates('sequence')
    def validate_sequence(self, value):
        if value == None:
            pass
        elif value < 0:
            raise ValidationError('Sequence must be an integer greater than or equal to 0.')
