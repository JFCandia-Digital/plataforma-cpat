import uuid
from config import db
from sqlalchemy import UniqueConstraint
from base_models.models import base_model
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model


BaseModelMixin  = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class InitiativeCompletedImplementModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "initiatives_completed_implement"
    __table_args__ = (
        UniqueConstraint("initiative_oae_id", "anio",  name="initiatives_completed_implement_unique"),
        {"schema": "plan"},
    )

    id                  = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    initiative_oae_id   = db.Column(UUID(as_uuid=True), db.ForeignKey("plan.initiatives_oaes.id"), nullable=False)
    anio                = db.Column(db.Integer, nullable=True)
    completed_implement = db.Column(db.Boolean, nullable=True, default=False)

    # Relationships
    initiatives_oaes = db.relationship("InitiativeOaeModel", back_populates="initiatives_completed_implement", lazy="subquery")
    
    