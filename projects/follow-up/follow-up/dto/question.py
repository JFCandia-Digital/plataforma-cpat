from marshmallow import fields, INCLUDE, validates, ValidationError

from .base import BaseModelSchema


class QuestionSchema(BaseModelSchema):

    class Meta:
        model = "QuestionModel"
        unknown = INCLUDE

    section = fields.Nested(
        "SectionSchema", dump_only=True, exclude=("question", "form"))
    section_id = fields.UUID()
    text = fields.Str(required=True)
    description = fields.Str(required=True)
    type = fields.Str(required=True)
    sequence = fields.Integer(required=False, allow_none=True)
    weighing = fields.Decimal(required=False)
    uploap_template = fields.Str(required=False)
    extension_file = fields.List(fields.Str(), load_default=list)


    # Denominator
    denominator_header = fields.Str(required=False)
    denominator_description = fields.Str(required=False)
    denominator_origen = fields.Str(required=False)
    denominator_origen_url = fields.Url(required=False)
    denominator_fixed_response = fields.Integer(required=False, allow_none=True)
    denominator_origen_type = fields.Str(required=False)

    # Numerator
    numerator_header = fields.Str(required=False)
    numerator_description = fields.Str(required=False)
    numerator_origen = fields.Str(required=False)
    numerator_origen_url = fields.Url(required=False)
    numerator_fixed_response = fields.Integer(required=False, allow_none=True)
    numerator_origen_type = fields.Str(required=False)

    # Alternatives
    item = fields.Nested("ItemSchema", many=True, dump_only=True, exclude=("question",))

    label = fields.Str()
    component = fields.Str()
    type_index = fields.Integer(required=False, allow_none=True)
    responses = fields.Nested("ResponsesSchema", many=True, dump_only=True)
    parent_id = fields.Str(required=False)
    clonable = fields.Boolean(required=False)
    group_id = fields.Str(required=False)
    read_only = fields.Boolean(required=False)
    optional = fields.Boolean(required=False)

    @validates('weighing')
    def validate_weighing(self, value):
        if not 0 <= value <= 100:
            raise ValidationError("La ponderación debe ser un valor entero entre 0 y 100")

    @validates('sequence')
    def validate_sequence(self, value):
        if value < 0:
            raise ValidationError('Sequence must be an integer greater than or equal to 0.')
