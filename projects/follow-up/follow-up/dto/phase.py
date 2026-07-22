from marshmallow import fields, INCLUDE

from .base import BaseModelSchema


class PhaseSchema(BaseModelSchema):
    class Meta:
        model = "PhaseModel"
        unknown = INCLUDE

    law_id = fields.UUID()
    law = fields.Nested("LawSchema", dump_only=True, exclude=("phase", "initiative", "axis"))
    name = fields.Str(required=True)
    description = fields.Str(required=True)

    initiative_id = fields.UUID(load_only=True)
    initiative = fields.Nested(
        "InitiativeSchema",
        dump_only=True,
        exclude=("law", "phase", "form", "axis"))
    axis = fields.Nested("AxisSchema", dump_only=True, exclude=("phase", "law", "initiative"), many=True)
