from config import db
from base_models.models import base_model
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)

class FormOaeWeighingModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "form_oae_weighing"
    __table_args__ = {'schema': 'public'}

    id = db.Column(db.BigInteger, primary_key=True, nullable=False)
    form_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.form.id"), nullable=False)
    oae_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.oae.id"), nullable=False)
    weighing = db.Column(db.Integer, nullable=False, default=0)
    state = db.Column(db.Boolean, nullable=True, default=False)
    active = db.Column(db.Boolean, nullable=True, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=db.func.now())
    update_at = db.Column(db.DateTime, nullable=False, default=db.func.now(), onupdate=db.func.now())
    deleted_at = db.Column(db.DateTime, nullable=True)
    last_updated = db.Column(db.DateTime, nullable=True)
