import uuid
from config import db
from base_models.models import base_model
from sqlalchemy.dialects.postgresql import UUID, JSON
from sqlalchemy_softdelete.generate_class import soft_delete_model

BaseModelMixin  = base_model(db)
SoftDeleteMixin = soft_delete_model(db)

class JobErrorModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "job_errors"
    __table_args__ = {'schema': 'history'}

    id         = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    period_id  = db.Column(UUID(as_uuid=True), nullable=False)
    error      = db.Column(db.Text, nullable=False)

