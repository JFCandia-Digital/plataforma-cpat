from datetime import datetime
from cpat_api.modules.reporte.config import db


class AuditModel(db.Model):
    """
    Abstract class to represent a model with audit fields.
    """
    __abstract__ = True
    order = db.Column('orden', db.Integer, nullable=True)
    created_at = db.Column('fecha_creacion', db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(
        'fecha_actualizacion',
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )
