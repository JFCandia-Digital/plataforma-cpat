import uuid
from config import db
from base_models.models import base_model
from sqlalchemy.dialects.postgresql import UUID, JSON
from sqlalchemy_softdelete.generate_class import soft_delete_model
from sqlalchemy import UniqueConstraint

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)

class ReportModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__ = "reports"
    __table_args__ = (
        UniqueConstraint(
            'label', name='reports_label_unique'
        ),
        {'schema': 'report'}
    )
    id          = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    label       = db.Column(db.String(80), nullable=False)
    name        = db.Column(db.Text, nullable=False)
    description = db.Column(db.Text, nullable=True)
    filters     = db.Column(JSON, nullable=True)
    extension   = db.Column(JSON, nullable=True)
    sequence    = db.Column(db.Integer, nullable=True)
    file_name   = db.Column(db.Text, nullable=True)
    active      = db.Column(db.Boolean, nullable=True, default=False)
    created_at  = db.Column(db.TIMESTAMP, nullable=False)
    update_at   = db.Column(db.TIMESTAMP, nullable=False)
    deleted_at  = db.Column(db.TIMESTAMP(timezone=True), nullable=True)

    reports_profiles = db.relationship("ReportProfileModel", back_populates="reports", lazy="subquery")


