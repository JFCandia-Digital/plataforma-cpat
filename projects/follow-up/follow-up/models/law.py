from config import db
from base_models.models import base_model
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy_softdelete.generate_class import soft_delete_model

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class LawModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "law"
    __table_args__ = {'schema': 'public'}

    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False, default="", server_default="")
    users = db.Column(JSONB, nullable=True)
    axis = db.relationship("AxisModel", back_populates="law")
    phase = db.relationship("PhaseModel", back_populates="law")
    initiative = db.relationship("InitiativeModel", back_populates="law")
    periods = db.relationship("PeriodModel", back_populates="law")

    #new relationships
    dimensions = db.relationship("DimensionModel", back_populates="law")
