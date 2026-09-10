from cpat_api.modules.reporte.config import db
from cpat_api.modules.reporte.models.base import AuditModel


class ReportProfile(AuditModel):
    """
    Class to represent a Report in CPAT.

    The CPAT platform has two types of reports. A statistics report with
    indicators that can be displayed as numbers or parts of a whole.
    A report can also be a downloadable document (consolidated).
    """

    # Table configuration
    __tablename__ = 'reportes_perfiles'
    __table_args__ = {'schema': 'cpat'}

    # Fields
    id = db.Column('id', db.Integer, primary_key=True, autoincrement=True)
    id_report = db.Column('id_reporte', db.Integer)
    id_profile = db.Column('id_perfil', db.Integer)
    active = db.Column('activo', db.Boolean, default=True)
   
    # def __str__(self):
    #     return self.name
