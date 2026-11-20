from backend.modules.reporte.config import db
from backend.modules.reporte.models.base import AuditModel


class Report(AuditModel):
    """
    Class to represent a Report in CPAT.

    Los reportes son documentos descargables (consolidados). Los reportes de
    indicadores se eliminaron junto con cpat.indicadores (migración 0156).
    """

    # Table configuration
    __tablename__ = "reportes"
    __table_args__ = {"schema": "cpat"}
    # Fields
    id = db.Column("id", db.Integer, primary_key=True, autoincrement=True)
    name = db.Column("nombre", db.String(128), nullable=False)
    description = db.Column("descripcion", db.String(255), nullable=True)
    view = db.Column("vista", db.String(64), nullable=True)
    # is_document = db.Column('documento', db.Boolean)
    # only_admin = db.Column('documento', db.Boolean)
    is_document = db.Column("documento", db.Boolean, default=False)
    only_admin = db.Column("solo_admin", db.Boolean, default=False)
    acronym = db.Column("acronimo", db.String(15), nullable=True)
    filters = db.Column("filtros", db.JSON, nullable=True)
    supported_formats = db.Column("formatos", db.JSON, nullable=True)

    def __str__(self):
        return self.name
