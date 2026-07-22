from config import db
from base_models.models import base_model
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)

class FormSubgroupModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "form_subgroup"
    __table_args__ = {'schema': 'public'}

    id = db.Column(db.BigInteger, primary_key=True, nullable=False)
    form_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.form.id"), nullable=False)
    subgroup_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.subgroup.id"), nullable=False)
    active = db.Column(db.Boolean(), nullable=True, default=True)
    created_at = db.Column(db.DateTime(), nullable=False, default=db.func.now())
    update_at = db.Column(db.DateTime(), nullable=False, default=db.func.now(), onupdate=db.func.now())
    deleted_at = db.Column(db.DateTime(), nullable=True)
    form = db.relationship("FormModel", back_populates="form_subgroup", lazy="subquery")
    subgroup = db.relationship("SubgroupModel", back_populates="form_subgroup", lazy="subquery")
