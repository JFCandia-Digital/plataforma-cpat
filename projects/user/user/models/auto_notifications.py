from config import db
from base_models.models import base_model
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model
import uuid


BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class AutoNotificationModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__ = "automatic_notifications"
    id = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    subject = db.Column(db.String(255), nullable=False)
    body = db.Column(db.Text, nullable=False)
    updated_by = db.Column(UUID(as_uuid=True), nullable=False)
    deleted_at = db.Column(db.String(255), nullable=True)
    active = db.Column(db.Boolean, nullable=True)
    label = db.Column(db.String(100))
    law_id = db.Column(UUID(as_uuid=True), nullable=True)


    def to_dict(self):
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}

