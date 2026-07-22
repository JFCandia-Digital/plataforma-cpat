from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model
from base_models.models import base_model
from config import db

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class DimensionModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "dimensions"
    __table_args__ = {'schema': 'plan'}

    id = db.Column(UUID(as_uuid=True), primary_key=True)
    law_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.law.id"), nullable=False)
    name = db.Column(db.Text, nullable=False)
    description = db.Column(db.Text, nullable=True)
    label = db.Column(db.Text, nullable=False)
    sequence = db.Column(db.Integer, nullable=True)

    #Relations
    law = db.relationship("LawModel", back_populates="dimensions", lazy="subquery")
    instruments = db.relationship("InstrumentModel", back_populates="dimensions", lazy="subquery")
