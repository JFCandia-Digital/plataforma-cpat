from marshmallow import fields

from .base import BaseModelSchema


class AxisSchema(BaseModelSchema):
    name = fields.Str(required=True)
    description = fields.Str(required=True)
    law_id = fields.UUID()
    law = fields.Nested("LawSchema", dump_only=True, exclude=("axis", "initiative", "phase"))
    icon = fields.Str()
    initiative = fields.Nested("InitiativeSchema", dump_only=True, exclude=("axis", "law", "form"))
    phase = fields.Nested("PhaseSchema", dump_only=True, exclude=("axis",), many=True)
