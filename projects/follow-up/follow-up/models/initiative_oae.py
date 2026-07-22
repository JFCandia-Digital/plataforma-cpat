import uuid
from config import db
from base_models.models import base_model
from sqlalchemy import UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class InitiativeOaeModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "initiatives_oaes"
    __table_args__ = (
        UniqueConstraint("initiative_id", "oae_id", name="initiatives_oaes_unique"),
        {"schema": "plan"},
    )

    id                  = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    subdimension_id     = db.Column(UUID(as_uuid=True), db.ForeignKey("plan.subdimensions.id"), nullable=False)
    initiative_id       = db.Column(UUID(as_uuid=True), db.ForeignKey("plan.initiatives_catalogs.id"), nullable=False)
    oae_id              = db.Column(UUID(as_uuid=True), db.ForeignKey("public.oae.id"), nullable=False)
    label               = db.Column(db.Text, nullable=True)
    name                = db.Column(db.Text, nullable=False)
    description         = db.Column(db.Text, nullable=True)
    gap                 = db.Column(db.Text, nullable=True)
    objetive            = db.Column(db.Text, nullable=True)
    responsible_area_id = db.Column(db.Text, nullable=True)
    cost_id             = db.Column(db.Text, nullable=True)
    process_indicator   = db.Column(db.Text, nullable=True)
    impact_indicator    = db.Column(db.Text, nullable=True)
    evaltic_code        = db.Column(db.Text, nullable=True)
    observation         = db.Column(db.Text, nullable=True)
    completed           = db.Column(db.Boolean, nullable=True, default=False)
    completed_single    = db.Column(db.Boolean, nullable=True, default=False)


    # Relationships
    oae                    = db.relationship("OaeModel", back_populates="initiatives_oaes", lazy="subquery")
    initiatives_catalogs   = db.relationship("InitiativeCatalogModel", back_populates="initiatives_oaes", lazy="subquery")
    activities_milestones  = db.relationship("ActivityMilestoneModel", back_populates="initiatives_oaes", lazy="select")
    subdimensions          = db.relationship("SubdimensionModel", back_populates="initiatives_oaes", lazy="subquery")
    initiatives_completed_implement = db.relationship("InitiativeCompletedImplementModel", back_populates="initiatives_oaes", lazy="subquery")


