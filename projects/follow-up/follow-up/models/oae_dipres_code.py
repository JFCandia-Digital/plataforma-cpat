import uuid
from config import db
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model
from base_models.models import base_model
from sqlalchemy import UniqueConstraint


BaseModelMixin  = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class OaeDipresCodeModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "oae_dipres_code"    
    __table_args__ = {"schema": "public"}

    id            = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    oae_id        = db.Column(UUID(as_uuid=True), db.ForeignKey("public.oae.id"), nullable=False)
    codigo_dipres = db.Column(db.String(10), nullable=False)
    anio          = db.Column(db.Integer, nullable=False)

    # Relationships
    oae = db.relationship("OaeModel", back_populates="oae_dipres_code", lazy="subquery")



