from config import db
from base_models.models import base_model
from sqlalchemy_softdelete.generate_class import soft_delete_model

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class ResourceModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__ = "resource"

    name = db.Column(db.String(255))
    permissions = db.relationship(
        "PermissionModel", back_populates="resources", lazy="subquery")
