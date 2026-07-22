from marshmallow import fields, INCLUDE, pre_load
from .base import BaseModelSchema


class InitiativeSchema(BaseModelSchema):
    class Meta:
        model = "InitiativeModel"
        unknown = INCLUDE

    name = fields.Str(required=True)
    description = fields.Str(required=True)
    clase = fields.Str(dump_only=True)
    #type = fields.Str(dump_only=True, required=False)
    axis_id = fields.Raw(load_only=True, required=False,  allow_none=True)
    axis = fields.Nested("AxisSchema", dump_only=True, exclude=("initiative", "law"), required=False)
    law_id = fields.UUID()
    law = fields.Nested(
        "LawSchema", dump_only=True, exclude=("initiative", "axis", "phase"))
    phase = fields.Nested(
        "PhaseSchema", dump_only=True, exclude=("initiative", "law"))
    form = fields.Nested("FormSchema", many=True, dump_only=True, exclude=("initiative",))

