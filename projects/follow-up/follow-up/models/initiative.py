from config import db
from base_models.models import base_model
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class InitiativeModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "initiative"
    __table_args__ = {'schema': 'public'}

    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False)
    clase = db.Column(db.String(255), nullable=False, default="DGD-obligatoria")
    axis_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.axis.id"), nullable=True)
    axis = db.relationship("AxisModel", back_populates="initiative", lazy="subquery")
    law_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.law.id"))
    law = db.relationship("LawModel", back_populates="initiative", lazy="subquery")

    phase = db.relationship(
        "PhaseModel",
        back_populates="initiative",
        uselist=False,
        lazy="subquery"
    )
    form = db.relationship(
        "FormModel", back_populates="initiative", lazy="subquery")
