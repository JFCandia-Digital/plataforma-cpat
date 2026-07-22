from config import db
from base_models.models import base_model
from sqlalchemy import UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID, NUMERIC
from sqlalchemy_softdelete.generate_class import soft_delete_model


BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class SubdimensionScoreOaeModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "subdimensions_scores_oaes"
    __table_args__ = (
        UniqueConstraint("subdimension_id", "oae_id", name="subdimensions_scores_oaes_unique"),
        {"schema": "plan"},
    )

    id               = db.Column(UUID(as_uuid=True), primary_key=True)
    subdimension_id  = db.Column(UUID(as_uuid=True), db.ForeignKey("plan.subdimensions.id"), nullable=False)
    oae_id           = db.Column(UUID(as_uuid=True), db.ForeignKey("public.oae.id"), nullable=False)
    prioritized      = db.Column(db.Boolean, nullable=False, default=False)
    score_max        = db.Column(db.Integer, nullable=True)
    score_oae        = db.Column(db.Integer, nullable=True)
    score_weighing   = db.Column(db.String, nullable=True)
    score_level      = db.Column(db.String, nullable=True)
    score_percentage = db.Column(NUMERIC(5, 2), nullable=True)
    score_detail     = db.Column(JSONB, nullable=True)
    not_applicable   = db.Column(db.Boolean, nullable=False, server_default="false")
    year_prioritization = db.Column(db.Integer, nullable=True)
    old_prioritization  = db.Column(db.Boolean, nullable=False, server_default="false")


    #Relationships
    subdimensions = db.relationship("SubdimensionModel", back_populates="subdimensions_scores_oaes", lazy="subquery")
    oae           = db.relationship("OaeModel", back_populates="subdimensions_scores_oaes", lazy="subquery")
