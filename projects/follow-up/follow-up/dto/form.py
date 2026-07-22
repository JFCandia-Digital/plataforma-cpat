from marshmallow import fields, validates, ValidationError

from .base import BaseModelSchema
from models import FormStateEnum


class FormSchema(BaseModelSchema):
    name = fields.Str(required=True)
    description = fields.Str(required=True)
    initiative_id = fields.UUID(required=True)
    initiative = fields.Nested("InitiativeSchema", dump_only=True, exclude=("form",))
    section = fields.Nested("SectionSchema", many=True, exclude=("form",))
    live_state = fields.Str(dump_only=True)
    '''state = fields.Function(
        lambda obj: obj.state.value if getattr(obj, "state", None) is not None else None,
        deserialize=lambda value: FormStateEnum(value) if value is not None else None
    )'''
    threshold_1 = fields.Integer(required=False, allow_none=True)
    threshold_2 = fields.Integer(required=False, allow_none=True)
    sequence = fields.Integer(required=False, allow_none=True)
    subgroup_id = fields.List(fields.Str(), load_only=True)
    form_subgroup = fields.Nested("FormSubgroupSchema", many=True, exclude=("form",))
    editar_detalle = fields.Boolean(load_only=True)
    stage = fields.Integer(required=False, allow_none=True, dump_default=1)

    @validates('threshold_1')
    def validate_treshold(self, value):
        if not 0 <= value <= 100:
            raise ValidationError('Treshold 1 must be an integer between 0 and 100')

    @validates('threshold_2')
    def validate_treshold(self, value):
        if not 0 <= value <= 100:
            raise ValidationError('Treshold 2 must be an integer between 0 and 100')
