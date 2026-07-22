import uuid
from config import db
from base_models.models import base_model
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy_softdelete.generate_class import soft_delete_model

BaseModelMixin  = base_model(db)
SoftDeleteMixin = soft_delete_model(db)

class CertificadosModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__ = "certificados"
    __table_args__ = {'schema': 'cpat'}

    codigo_tramite     = db.Column(db.String, primary_key=True, nullable=False)
    certificado        = db.Column(db.String, nullable=True)
    institucion        = db.Column(db.String, nullable=True)
    codigo_institucion = db.Column(db.String, nullable=True)
    estado             = db.Column(db.String, nullable=True)

    def to_dict(self):
        return {
            "codigo_tramite": self.codigo_tramite,
            "certificado": self.certificado,
            "institucion": self.institucion,
            "codigo_institucion": self.codigo_institucion,
            "estado": self.estado
        }