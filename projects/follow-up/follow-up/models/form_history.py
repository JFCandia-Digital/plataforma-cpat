import uuid
from config import db
from base_models.models import base_model
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy_softdelete.generate_class import soft_delete_model
from sqlalchemy import UniqueConstraint, PrimaryKeyConstraint, BigInteger

BaseModelMixin  = base_model(db)
SoftDeleteMixin = soft_delete_model(db)

class FormHistoryModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__ = "forms_history"
    __table_args__ = (
        UniqueConstraint(
            'law_id', 'period_id', 'oae_id', 'form_id', name='forms_history_unique'
        ), {'schema': 'history'}

    )
    id               = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    law_id           = db.Column(UUID(as_uuid=True), nullable=False)
    period_id        = db.Column(UUID(as_uuid=True), nullable=False)
    oae_id           = db.Column(UUID(as_uuid=True), nullable=False)
    law_name         = db.Column(db.Text, nullable=False)
    period_name      = db.Column(db.Text, nullable=False)
    oae_code         = db.Column(db.Text, nullable=False)
    oae_name         = db.Column(db.Text, nullable=False)
    form_id          = db.Column(UUID(as_uuid=True), nullable=True)
    law_metadata     = db.Column(JSONB, nullable=True)
    form_metadata    = db.Column(JSONB, nullable=True)
    period_sent_at   = db.Column(db.TIMESTAMP, nullable=True)
    active           = db.Column(db.Boolean, nullable=True)
    created_at       = db.Column(db.TIMESTAMP, nullable=False)
    update_at        = db.Column(db.TIMESTAMP, nullable=False)
    deleted_at       = db.Column(db.TIMESTAMP(timezone=True), nullable=True)

