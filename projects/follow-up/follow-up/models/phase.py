from config import db
from base_models.models import base_model
from sqlalchemy_softdelete.generate_class import soft_delete_model
from sqlalchemy.dialects.postgresql import UUID

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


# Metas
class PhaseModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "phase"
    __table_args__ = {'schema': 'public'}

    law_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.law.id"))
    law = db.relationship("LawModel", back_populates="phase", lazy="subquery")
    axis = db.relationship(
        "AxisModel", back_populates="phase", secondary="public.axis_phase", lazy="subquery")
    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False, default="", server_default="")

    initiative_id = db.Column(
        UUID(as_uuid=True), db.ForeignKey("public.initiative.id"), unique=True)
    initiative = db.relationship(
        "InitiativeModel", back_populates="phase", uselist=False, lazy="subquery")
