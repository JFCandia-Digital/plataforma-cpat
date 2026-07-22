from marshmallow import fields
from .base import BaseModelSchema


class OaeSubgroupSchema(BaseModelSchema):

    class Meta:
        model = "OaeSubgroupModel"

    oae_id = fields.UUID(required=True)
    subgroup_id = fields.UUID(required=True)
    #active = fields.Bool(required=False)
    #created_at = fields.DateTime(required=True)
    #update_at = fields.DateTime(required=True)
    #deleted_at = fields.DateTime(required=False)

