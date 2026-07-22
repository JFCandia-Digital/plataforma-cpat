from config import db
from base_models.models import base_model
from sqlalchemy_softdelete.generate_class import soft_delete_model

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
    cargo = db.Column(db.String(100), nullable=True)
    roles = db.relationship(
        "RoleModel", 
        back_populates="users", 
        secondary="users_oaes_roles", 
        overlaps="roles",
        #lazy="subquery"
        lazy="noload")
    oae = db.relationship(
        "OAEModel",
        back_populates="users",
        secondary="users_oaes_roles",
        overlaps="roles",
        lazy="subquery"
    )
    recipients = db.relationship(
        "RecipientsModel",
        back_populates="user",
        lazy="subquery"
    )

    def add_role(self, role):
        self.roles.append(role)

    def add_roles(self, roles):
        for role in roles:
            self.add_role(role)

    def get_roles(self):
        for role in self.roles:
            yield role

    def touch(self):
        with db.engine.connect() as conn:
            stmt = db.update(UserModel).where(UserModel.id == self.id)
            conn.execute(stmt)

    def to_dict_report(self):
        return {
            'Institución': ', '.join([oae.descripcion for oae in self.oae]),
            'Nombre': self.nombres,
            'Apellido paterno': self.apellido_paterno,
            'Apellido materno': self.apellido_materno if self.apellido_materno != 'NaN' else '',
            'Email': self.email,
            'Perfil': ', '.join([role.displayName for role in self.roles]),
            # !TODO '¿Cargo?': self.grupo_institucion
        }
