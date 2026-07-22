import uuid
from config import db
from base_models.models import base_model
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy_softdelete.generate_class import soft_delete_model


BaseModelMixin  = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class ActivityMilestoneModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "activities_milestones"
    __table_args__ = {"schema": "plan"}

    id                 = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    initiative_oae_id  = db.Column(UUID(as_uuid=True), db.ForeignKey("plan.initiatives_oaes.id"), nullable=False)
    name               = db.Column(db.Text, nullable=False)
    description        = db.Column(db.Text, nullable=True)
    start_date         = db.Column(db.DateTime, nullable=True)
    end_date           = db.Column(db.DateTime, nullable=True)
    observation        = db.Column(db.Text, nullable=True)
    label              = db.Column(db.Text, nullable=True)
    sequence           = db.Column(db.Integer, nullable=True)
    type_id            = db.Column(db.Integer, nullable=False, default=1)
    predefined         = db.Column(db.Boolean, nullable=False, default=False)
    parent_id          = db.Column(db.Text, nullable=True)
    type_milestone     = db.Column(db.Text, nullable=True)
    updated_by         = db.Column(JSONB, nullable=True) 
    response           = db.Column(JSONB, nullable=True)
    completed          = db.Column(db.Boolean, nullable=True, default=False)
    not_applicable     = db.Column(db.Boolean, nullable=True)
    postponed          = db.Column(db.Boolean, nullable=True)
    prev_mil_date      = db.Column(db.DateTime, nullable=True)


    # Relationships
    initiatives_oaes         = db.relationship("InitiativeOaeModel", back_populates="activities_milestones", lazy="select")

