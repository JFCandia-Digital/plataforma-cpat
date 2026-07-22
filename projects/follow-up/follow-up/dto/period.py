from marshmallow import fields, INCLUDE

from .base import BaseModelSchema


class PeriodSchema(BaseModelSchema):
    class Meta:
        model = "PeriodModel"
        unknown = INCLUDE

    name = fields.Str(required=True)
    description = fields.Str(required=True)
    start = fields.DateTime(required=True)
    end = fields.DateTime(required=True)
    initiatives = fields.Nested("InitiativeSchema", many=True, dump_only=True, exclude=("form", "axis", "law"))
    law_id = fields.UUID(required=True)
    stages = fields.Dict(required=False, allow_none=True)
    law = fields.Nested("LawSchema", dump_only=True, exclude=("periods", "axis", "phase", "initiative"))

