from config import db

from sqlalchemy_softdelete.generate_class import soft_delete_model
from base_models.models import base_model

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)

class UserModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__ = "users"

    rut_numero = db.Column(db.Integer, unique=True, nullable=False, index=True)
    rut_dv = db.Column(db.String(1), nullable=False)
    email = db.Column(db.String(100), nullable=True)
    nombres = db.Column(db.String(100), nullable=False)
    apellido_paterno = db.Column(db.String(100), nullable=True)
    apellido_materno = db.Column(db.String(100), nullable=True)
    roles = db.relationship(
        "RoleModel", 
        secondary="users_oaes_roles", 
        back_populates="users", 
        lazy="subquery",
        overlaps="users, roles"
    )
    oae = db.relationship(
        "OAEModel", 
        secondary="users_oaes_roles", 
        back_populates='users',
        lazy="subquery",
        overlaps="roles, oae"
    )

    def touch(self):
        with db.engine.connect() as conn:
            stmt = db.update(UserModel).where(UserModel.id == self.id)
            conn.execute(stmt)
