import uuid
from config import db
from sqlalchemy import UniqueConstraint
from base_models.models import base_model
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model


BaseModelMixin  = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class GeneratedFileModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "generated_files"
    __table_args__ = (
        UniqueConstraint("oae_id", "period_id", "type_file", name="type_file_unq"),
        {"schema": "public"},
    )
    id        = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    oae_id    = db.Column(UUID(as_uuid=True), db.ForeignKey("public.oae.id"), nullable=False)
    period_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.period.id"), nullable=False)
    type_file = db.Column(db.String(25), nullable=False)
    name      = db.Column(db.Text, nullable=False)
    stage     = db.Column(db.String(25), nullable=False)


    # Relationships
    oae     = db.relationship("OaeModel", back_populates="generated_files", lazy="select")
    periods = db.relationship("PeriodModel", back_populates="generated_files", lazy="select")

















