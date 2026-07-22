from config import db
from base_models.models import base_model
from sqlalchemy_softdelete.generate_class import soft_delete_model
from sqlalchemy.dialects.postgresql import UUID

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class RolesPermissions(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__ = "roles_permissions"

    role_id = db.Column(UUID(as_uuid=True), db.ForeignKey("role.id"))
    permission_id = db.Column(
        UUID(as_uuid=True), db.ForeignKey("permission.id"))
