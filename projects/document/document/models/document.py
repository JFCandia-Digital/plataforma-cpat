from config import db
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model
from base_models.models import base_model

SoftDeleteMixin = soft_delete_model(db)
BaseModelMixin = base_model(db)


class DocumentModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__ = "documents"

    filename = db.Column(db.String(255), nullable=False)
    s3_url = db.Column(db.String(255), nullable=False)
    user_id = db.Column(UUID(as_uuid=True), nullable=False)
