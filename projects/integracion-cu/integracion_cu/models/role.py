from config import db
from base_models.models import base_model
from sqlalchemy_softdelete.generate_class import soft_delete_model

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class RoleModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__ = "role"

    displayName = db.Column(db.String(255))
    name = db.Column(db.String(255))
    oae = db.relationship(
        "OAEModel", 
        secondary="users_oaes_roles", 
        back_populates='roles',
        lazy="subquery",
        overlaps="roles, oae"
    )
    users = db.relationship(
        "UserModel",
        secondary="users_oaes_roles",
        back_populates='roles',
        lazy="subquery",
        overlaps="users, oae"
    )

    @staticmethod
    def get_by_name(name):
        return RoleModel.query.filter_by(name=name).first()
