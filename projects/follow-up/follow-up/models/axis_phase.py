from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model
from base_models.models import base_model
from config import db

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class AxisPhase(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "axis_phase"
    __table_args__ = {'schema': 'public'}

    axis_id = db.Column(
        UUID(as_uuid=True), db.ForeignKey("public.axis.id"), primary_key=True, nullable=False)
    phase_id = db.Column(
        UUID(as_uuid=True), db.ForeignKey("public.phase.id"), primary_key=True, nullable=False)
