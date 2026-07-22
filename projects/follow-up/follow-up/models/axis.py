import datetime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model
from base_models.models import base_model
from config import db

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class AxisModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "axis"
    __table_args__ = {'schema': 'public'}

    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.String(255), nullable=False)
    law_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.law.id"))
    law = db.relationship("LawModel", back_populates="axis", lazy="subquery")
    icon = db.Column(db.Text)
    initiative = db.relationship(
        "InitiativeModel", back_populates="axis", lazy="subquery")
    # Metas
    phase = db.relationship(
        "PhaseModel", back_populates="axis", secondary="public.axis_phase", lazy="subquery")
