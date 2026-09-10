from marshmallow import Schema, fields
from cpat_api.modules.reporte.config.extensions import ma
from cpat_api.modules.reporte.models.indicator import Indicator
from marshmallow_sqlalchemy import SQLAlchemyAutoSchema

class IndicatorDetailScheme(Schema):
    """
    Schema to represent the detail of an indicator.
    """

    name = fields.Str(dump_only=True)
    is_visible = fields.Bool(dump_only=True)
    kind = fields.Str(dump_only=True)
    value = fields.String(dump_only=True)
    percent = fields.String(dump_only=True)


class IndicatorSchema(SQLAlchemyAutoSchema):
    """
    Schema to represent an indicator (CRUD).
    """

    class Meta:
        model = Indicator
        load_instance = True
        include_fk = True
