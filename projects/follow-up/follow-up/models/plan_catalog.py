from config import db
from base_models.models import base_model
from sqlalchemy import UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class PlanCatalogModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "plan_catalogs"
    __table_args__ = (
        UniqueConstraint("des_table", "cod_table", "rel_table", name="plan_catalogs_unique_1"),
        {"schema": "plan"},
    )

    id        = db.Column(UUID(as_uuid=True), primary_key=True)
    des_table = db.Column(db.String(150), nullable=False)
    id_table  = db.Column(db.Integer, nullable=False, default=0, server_default="0")
    cod_table = db.Column(db.Integer, nullable=False, default=0, server_default="0")
    rel_table = db.Column(db.Integer, nullable=False, default=0, server_default="0")
    sequence  = db.Column(db.Integer, nullable=True)