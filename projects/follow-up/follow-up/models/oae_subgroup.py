from config import db
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model
from base_models.models import base_model


BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)

class OaeSubgroupModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "oae_subgroup"
    __table_args__ = {'schema': 'public'}

    oae_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.oae.id"), nullable=False)
    subgroup_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.subgroup.id"), nullable=False)
    #active = db.Column(db.Boolean(), nullable=True)
    #created_at = db.Column(db.DateTime, nullable=False, default=db.func.now())
    #update_at = db.Column(db.DateTime, nullable=False, default=db.func.now(), onupdate=db.func.now())
    #deleted_at = db.Column(db.DateTime, nullable=True)
    subgroup = db.relationship('SubgroupModel', back_populates='oae_subgroup')
    oae = db.relationship('OaeModel', backref='oae_subgroup')



