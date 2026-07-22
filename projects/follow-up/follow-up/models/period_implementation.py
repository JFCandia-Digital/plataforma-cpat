import uuid
from config import db
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model
from base_models.models import base_model
from sqlalchemy import UniqueConstraint


BaseModelMixin  = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class PeriodImplementationModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "period_implementation"
    __table_args__ = (
        UniqueConstraint("oae_id", "period_id", "period_oae_state_id", name="period_implementation_unq"),
        {"schema": "public"},
    )
    id = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    oae_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.oae.id"), nullable=False)
    period_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.period.id"), nullable=False)
    period_oae_state_id = db.Column(db.Integer, db.ForeignKey("public.period_oae_state.id"), nullable=False, default=5)
    sent_at = db.Column(db.DateTime, nullable=True)


    # Relationships
    periods          = db.relationship("PeriodModel", back_populates="period_implementation", lazy="subquery")
    oae              = db.relationship("OaeModel", back_populates="period_implementation", lazy="subquery")
    period_oae_state = db.relationship("PeriodOaeStateModel", back_populates="period_implementation", lazy="subquery")
