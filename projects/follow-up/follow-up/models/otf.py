import uuid
from config import db
from base_models.models import base_model
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model


BaseModelMixin  = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class OtfModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__ = "otf"
    title      = db.Column(db.Text, nullable=False)
    body       = db.Column(db.Text, nullable=False)
    label      = db.Column(db.String(100))
    stage      = db.Column(db.Integer, nullable=True, default=1, server_default="1")
    law_id     = db.Column(UUID(as_uuid=True), nullable=True)
    updated_by = db.Column(UUID(as_uuid=True), nullable=False)


    def to_dict(self):
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}