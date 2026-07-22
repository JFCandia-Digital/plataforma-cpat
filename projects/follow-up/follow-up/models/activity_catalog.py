from config import db
from base_models.models import base_model
from sqlalchemy import UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class ActivityCatalogModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "activities_catalogs"
    __table_args__ = (
        UniqueConstraint("initiative_id", "name",  name="activities_catalogs_unique"),
        {"schema": "plan"},
    )

    id             = db.Column(UUID(as_uuid=True), primary_key=True)
    initiative_id  = db.Column(UUID(as_uuid=True), db.ForeignKey("plan.initiatives_catalogs.id"), nullable=False)
    label          = db.Column(db.Text, nullable=True)
    name           = db.Column(db.Text, nullable=False)
    description    = db.Column(db.Text, nullable=True)
    type_id        = db.Column(db.Integer, nullable=True)
    sequence       = db.Column(db.Integer, nullable=True)
    parent_id      = db.Column(db.Text, nullable=True)
    type_milestone = db.Column(db.Text, nullable=True)


    # Relationships
    initiatives_catalogs  = db.relationship("InitiativeCatalogModel", back_populates="activities_catalogs", lazy="subquery")
