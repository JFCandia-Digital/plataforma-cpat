from config import db
from base_models.models import base_model
from sqlalchemy_softdelete.generate_class import soft_delete_model
from sqlalchemy.dialects.postgresql import UUID

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class PermissionModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__ = "permission"
    action = db.Column(db.String(255))
    resource_id = db.Column(UUID(as_uuid=True), db.ForeignKey("resource.id"))
    resources = db.relationship("ResourceModel", back_populates="permissions", lazy="subquery")
    roles = db.relationship(
        "RoleModel", back_populates="permissions", secondary="roles_permissions", lazy="subquery")
