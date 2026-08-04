from config import db
from base_models.models import base_model
from sqlalchemy_softdelete.generate_class import soft_delete_model
from sqlalchemy.dialects.postgresql import UUID

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class UsersOaesRoles(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__ = "users_oaes_roles"

    user_id = db.Column(
        UUID(as_uuid=True), 
        db.ForeignKey("users.id", name="users_oaes_roles_user_id_fkey")
    )
    role_id = db.Column(
        UUID(as_uuid=True), 
        db.ForeignKey("role.id", name="users_oaes_roles_role_id_fkey")
    )
    oae_id = db.Column(
        UUID(as_uuid=True), 
        db.ForeignKey("oae.id", name="users_oaes_roles_oae_id_fkey")
    )
