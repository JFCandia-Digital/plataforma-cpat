from config import db
from base_models.models import base_model
from sqlalchemy_softdelete.generate_class import soft_delete_model

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class RoleModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__ = "role"

    displayName = db.Column(db.String(255))
    name = db.Column(db.String(255))
    limit = db.Column(db.Integer)
    scope = db.Column(db.Text)
    users = db.relationship(
        "UserModel", 
        back_populates="roles", 
        secondary="users_oaes_roles", 
        overlaps="oae",
        lazy="subquery"
    )
    permissions = db.relationship(
        "PermissionModel", 
        back_populates="roles", 
        secondary="roles_permissions", 
        lazy="subquery"
    )
    oae = db.relationship(
        "OAEModel", 
        back_populates="roles", 
        secondary="users_oaes_roles", 
        overlaps="roles,users,oae",
        lazy="subquery"
    )

    @staticmethod
    def get_by_name(name):
        return RoleModel.query.filter_by(name=name).first()
