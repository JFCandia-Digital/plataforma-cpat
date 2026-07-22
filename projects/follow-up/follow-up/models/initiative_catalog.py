from config import db
from base_models.models import base_model
from sqlalchemy import UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class InitiativeCatalogModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "initiatives_catalogs"
    __table_args__ = (
        UniqueConstraint("subdimension_id", "name", name="initiatives_catalogs_unique"),
        {"schema": "plan"},
    )

    id               = db.Column(UUID(as_uuid=True), primary_key=True)
    subdimension_id  = db.Column(UUID(as_uuid=True), db.ForeignKey("plan.subdimensions.id"), nullable=False)
    label            = db.Column(db.Text, nullable=True)
    name             = db.Column(db.Text, nullable=False)
    description      = db.Column(db.Text, nullable=True)
    gap              = db.Column(db.Text, nullable=True)
    process_indicator= db.Column(db.Text, nullable=True)
    impact_indicator = db.Column(db.Text, nullable=True)
    objetive         = db.Column(db.Text, nullable=True)
    level            = db.Column(db.Text, nullable=True)


    # Relationships
    subdimensions       = db.relationship("SubdimensionModel", back_populates="initiatives_catalogs", lazy="subquery")
    initiatives_oaes    = db.relationship("InitiativeOaeModel", back_populates="initiatives_catalogs", lazy="subquery")
    activities_catalogs = db.relationship("ActivityCatalogModel", back_populates="initiatives_catalogs", lazy="subquery")