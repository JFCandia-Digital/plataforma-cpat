from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy_softdelete.generate_class import soft_delete_model
from base_models.models import base_model
from config import db

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class InstrumentOaeStatisticModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "instruments_oaes_statistics"
    __table_args__ = {'schema': 'plan'}

    id = db.Column(UUID(as_uuid=True), primary_key=True)
    instrument_id = db.Column(UUID(as_uuid=True), db.ForeignKey("plan.instruments.id"), nullable=False)
    oae_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.oae.id"), nullable=False)
    statistic = db.Column(JSONB, nullable=True)
    not_applicable = db.Column(db.Boolean, nullable=True, server_default="false")


    #Relationships
    instruments = db.relationship("InstrumentModel", back_populates="instruments_oaes_statistics", lazy="subquery")
    oae = db.relationship("OaeModel", back_populates="instruments_oaes_statistics", lazy="subquery")
