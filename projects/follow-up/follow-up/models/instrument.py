from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model
from base_models.models import base_model
from config import db

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class InstrumentModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "instruments"
    __table_args__ = {'schema': 'plan'}

    id = db.Column(UUID(as_uuid=True), primary_key=True)
    dimension_id = db.Column(UUID(as_uuid=True), db.ForeignKey("plan.dimensions.id"), nullable=False)
    name = db.Column(db.Text, nullable=False)
    description = db.Column(db.Text, nullable=True)
    label = db.Column(db.Text, nullable=True)
    sequence = db.Column(db.Integer, nullable=True)

    #Relationships
    dimensions = db.relationship("DimensionModel", back_populates="instruments", lazy="subquery")
    subdimensions = db.relationship("SubdimensionModel", back_populates="instruments", lazy="subquery")
    instruments_oaes_statistics = db.relationship("InstrumentOaeStatisticModel",back_populates="instruments",lazy="subquery")


