from marshmallow import Schema, fields


class FormSubgroupSchema(Schema):
    __tablename__ = "form_subgroup"

    id = fields.Integer(nullable=False)
    form = fields.Nested("FormSchema", dump_only=True)
    subgroup = fields.Nested("SubgroupSchema", many=False, dump_only=True)
    active = fields.Boolean()
    created_at = fields.DateTime(dump_only=True)
    update_at = fields.DateTime(dump_only=True)
    deleted_at = fields.DateTime(dump_only=True)