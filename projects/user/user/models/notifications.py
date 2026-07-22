from config import db
from base_models.models import base_model
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model
import uuid


BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class NotificationsModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__ = "notifications"
    id = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    subject = db.Column(db.String(255), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_by = db.Column(UUID(as_uuid=True), nullable=True)
    active = db.Column(db.Boolean, nullable=True)
    law_id = db.Column(UUID(as_uuid=True), nullable=True)
    profiles = db.Column(db.Text, nullable=True)
    deleted_at = db.Column(db.String(255), nullable=True)

    recipients = db.relationship("RecipientsModel", back_populates="notification", lazy="subquery")
