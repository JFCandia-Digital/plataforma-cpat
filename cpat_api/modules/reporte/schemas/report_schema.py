from marshmallow import Schema, fields
from cpat_api.modules.reporte.config.extensions import ma
from cpat_api.modules.reporte.models.report import Report
from cpat_api.modules.reporte.schemas.indicator_schema import IndicatorDetailScheme, IndicatorSchema


class ReportDetailSchema(Schema):
    """
    Schema to represent the detail of a report.
    """
    id = fields.Int(dump_only=True)
    name = fields.Str(dump_only=True)
    view = fields.Str(dump_only=True)
    indicators = fields.List(fields.Nested(IndicatorDetailScheme), dump_only=True)


'''
'id': 6,
'name': 'Consolidado de procedimientos administrativos y trámites',
'description': 'Contiene el detalle de lo informado por todas las instituciones que forman parte del CPAT, en el módulo registro.', 
'filters': '{"Seleccione tipo de reporte": {"options": ["Municipios","Nivel central"], "required": true}}',
{'_sa_instance_state': <sqlalchemy.orm.state.InstanceState object at 0x7fcc7d2a48f0>, 
'supported_formats': '["csv", "xlsx"]', 
'view': None, 
'only_admin': True,
'order': 1, 'updated_at': '2023-08-18 09:33:12.000', 
'is_document': True, 
'acronym': 'CAPF',
'created_at': '2023-08-18 09:33:11.000'}
'''

class ReportDocumentSchema(Schema):
    """
    Schema to represent the report as a document.
    """
    id = fields.Int(dump_only=True, data_key='id')
    name = fields.Str(dump_only=True, data_key='nombre')
    description = fields.Str(dump_only=True, data_key='descripcion')
    filters = fields.Dict(dump_only=True, data_key='filtros')
    required = fields.List(fields.Str(), dump_only=True, data_key='requeridos')
    supported_formats = fields.List(fields.Str(), dump_only=True, data_key='formatos')


class ReportFileSchema(Schema):
    """
    Schema to represent the report as a file.
    """
    link = fields.Url(dump_only=True)


class ReportSchema(ma.SQLAlchemyAutoSchema):
    """
    Schema to represent a report (CRUD).
    """
    indicators = ma.Nested(IndicatorSchema, many=True)

    class Meta:
        model = Report
        load_instance = True
        include_fk = True
