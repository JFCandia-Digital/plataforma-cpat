from cpat_api.modules.reporte.config import db
from cpat_api.modules.reporte.models.base import AuditModel


class Report(AuditModel):
    """
    Class to represent a Report in CPAT.

    The CPAT platform has two types of reports. A statistics report with
    indicators that can be displayed as numbers or parts of a whole.
    A report can also be a downloadable document (consolidated).
    """

    # Table configuration
    __tablename__ = 'reportes'
    __table_args__ = {'schema': 'cpat'}
    # Fields
    id = db.Column('id', db.Integer, primary_key=True, autoincrement=True)
    name = db.Column('nombre', db.String(128), nullable=False)
    description = db.Column('descripcion', db.String(255), nullable=True)
    view = db.Column('vista', db.String(64), nullable=True)
    # is_document = db.Column('documento', db.Boolean)
    # only_admin = db.Column('documento', db.Boolean)
    is_document = db.Column('documento', db.Boolean, default=False)
    only_admin = db.Column('solo_admin', db.Boolean, default=False)
    acronym = db.Column('acronimo', db.String(15), nullable=True)
    filters = db.Column('filtros', db.JSON, nullable=True)
    supported_formats = db.Column('formatos', db.JSON, nullable=True)
    indicators = db.relationship(
        'Indicator', backref='reports', lazy=True, cascade='all, delete', order_by='asc(Indicator.order)'
    )

    def __str__(self):
        return self.name
