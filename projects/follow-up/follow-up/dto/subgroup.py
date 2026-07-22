from marshmallow import fields, EXCLUDE
from .base import BaseModelSchema


class SubgroupSchema(BaseModelSchema):

    class Meta:
        model = "SubgroupModel"
        unknown = EXCLUDE

    name = fields.Str()
    law_id = fields.UUID()
    form_subgroup = fields.Nested("FormSubgroupSchema", dump_only=True)
    oae_subgroup = fields.List(fields.Dict(keys=fields.Str(), values=fields.Raw()), load_only=True)
    description = fields.Str(allow_none=True)

