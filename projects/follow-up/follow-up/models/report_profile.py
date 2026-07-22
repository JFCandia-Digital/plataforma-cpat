import uuid
from config import db
from base_models.models import base_model
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model
from sqlalchemy import UniqueConstraint


BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)

class ReportProfileModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__ = "reports_profiles"
    __table_args__ = (
        UniqueConstraint(
            'report_id', 'role_id', 'law_id', name='reports_profiles_unique'
        ),
        {'schema': 'report'}
    )
    id        = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id = db.Column(UUID(as_uuid=True), db.ForeignKey('report.reports.id'), nullable=False)
    role_id    = db.Column(UUID(as_uuid=True), db.ForeignKey('public.role.id'), nullable=True)
    law_id     = db.Column(UUID(as_uuid=True), db.ForeignKey('public.law.id'), nullable=True)
    active     = db.Column(db.Boolean, nullable=True, server_default='false')
    created_at = db.Column(db.TIMESTAMP, nullable=False)
    update_at  = db.Column(db.TIMESTAMP, nullable=False)
    deleted_at = db.Column(db.TIMESTAMP(timezone=True), nullable=True)

    reports = db.relationship("ReportModel", back_populates="reports_profiles")
    #role = db.relationship("RolesModel", back_populates="reports_profiles")
    #law = db.relationship("LawModel", back_populates="reports_profiles")