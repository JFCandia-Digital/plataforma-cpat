from config import db
from base_models.models import base_model
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model
import uuid


BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class RecipientsModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__ = "recipients"
    id = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = db.Column(UUID(as_uuid=True), db.ForeignKey('users.id'), nullable=False)
    notification_id = db.Column(UUID(as_uuid=True), db.ForeignKey('notifications.id'), nullable=False)
    active = db.Column(db.Boolean, nullable=True)
    deleted_at = db.Column(db.String(255), nullable=True)

    user = db.relationship("UserModel", back_populates="recipients")
    notification = db.relationship("NotificationsModel", back_populates="recipients")

