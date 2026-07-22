from marshmallow import fields, INCLUDE

from .base import BaseModelSchema



class LawSchema(BaseModelSchema):
    class Meta:
        model = "LawModel"
        unknown = INCLUDE

    name = fields.Str(required=True)
    description = fields.Str(required=True)
    users = fields.List(fields.String(), required=False, allow_none=True)
    periods = fields.Nested("PeriodSchema", dump_only=True, many=True, exclude=("law",))
    axis = fields.Nested(
        "AxisSchema", dump_only=True, many=True, exclude=("law", "initiative", "phase"))
    phase = fields.Nested(
        "PhaseSchema", dump_only=True, many=True, exclude=("law", "initiative", "axis"))
    initiative = fields.Nested(
        "InitiativeSchema", many=True, dump_only=True, exclude=("law", "axis", "phase", "form"))
