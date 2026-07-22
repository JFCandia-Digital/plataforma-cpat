import uuid
from config import db
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model
from base_models.models import base_model


BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class OaeObjetiveModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__ = "oae_objetives"
    __table_args__ = {'schema': 'plan'}

    id = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    oae_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.oae.id"), nullable=False)
    objetive = db.Column(db.Text, nullable=True)
    percentage = db.Column(db.Integer, nullable=True)


    # Relationships
    oae = db.relationship("OaeModel", back_populates="oae_objetives", lazy="subquery")
