from config import db
from base_models.models import base_model
from sqlalchemy import UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class SubdimensionModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "subdimensions"
    __table_args__ = (
        UniqueConstraint('instrument_id', 'label', name='subdimensions_unique_1'),
        {'schema': 'plan'}
    )

    id            = db.Column(UUID(as_uuid=True), primary_key=True)
    instrument_id = db.Column(UUID(as_uuid=True), db.ForeignKey("plan.instruments.id"), nullable=False)
    name          = db.Column(db.Text, nullable=False)
    description   = db.Column(db.Text, nullable=True)
    threshold_1   = db.Column(db.Integer, nullable=True)
    threshold_2   = db.Column(db.Integer, nullable=True)
    threshold_3   = db.Column(db.Integer, nullable=True)
    threshold_4   = db.Column(db.Integer, nullable=True)
    sequence      = db.Column(db.Integer, nullable=True)
    label         = db.Column(db.Text, nullable=True)
    weighter      = db.Column(db.Text, nullable=True)


    #Relationships
    instruments               = db.relationship("InstrumentModel", back_populates="subdimensions", lazy="subquery")
    initiatives_catalogs      = db.relationship("InitiativeCatalogModel", back_populates="subdimensions", lazy="subquery")
    subdimensions_questions   = db.relationship("SubdimensionQuestionModel", back_populates="subdimensions", lazy="subquery")
    subdimensions_scores_oaes = db.relationship("SubdimensionScoreOaeModel", back_populates="subdimensions", lazy="subquery")
    initiatives_oaes          = db.relationship("InitiativeOaeModel", back_populates="subdimensions", lazy="subquery")





