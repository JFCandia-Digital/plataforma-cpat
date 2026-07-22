from sqlalchemy_softdelete.generate_class import soft_delete_model
from sqlalchemy.dialects.postgresql import UUID
from base_models.models import base_model
from config import db

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)

class SubgroupModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "subgroup"
    __table_args__ = {'schema': 'public'}

    name = db.Column(db.String(255))
    law_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.law.id"))
    form_subgroup = db.relationship("FormSubgroupModel", back_populates="subgroup", lazy="subquery")
    oae_subgroup = db.relationship("OaeSubgroupModel", back_populates="subgroup", lazy="subquery")
    description = db.Column(db.Text, nullable=True)