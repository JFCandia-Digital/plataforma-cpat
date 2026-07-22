from flask_seeder import Seeder
from models import RoleModel
from config import roleId


class Role(RoleModel):
    def __init__(self, id=None, name=None, displayName=None):
        self.id = id
        self.name = name
        self.displayName = displayName

# All seeders inherit from Seeder


roles = [
    {"id": roleId.role_super_admin,
        "displayName": "Super Administrador", "name": "super_admin"},
    {"id": roleId.role_coordinacion_agenda, "displayName": "Coordinación de Agenda",
        "name": "coordinacion_agenda"},
    {"id": roleId.role_admin_institucional, "displayName": "Administrador Institucional",
        "name": "admin_institucional"},
    {"id": roleId.role_equipo_trabajo, "displayName": "Equipo de Trabajo",
        "name": "equipo_trabajo"},
    {"id": roleId.role_usuario_institucional, "displayName": "Usuario Institucional",
        "name": "usuario_institucional"},
    {"id": roleId.role_invitado, "displayName": "Invitado", "name": "invitado"},
    {"id": roleId.role_ctd, "displayName": "CTD", "name": "ctd"},
]


class RoleSeeder(Seeder):
    def __init__(self, db=None):
        super().__init__(db=db)
        self.priority = 2

    # run() will be called by Flask-Seeder
    def run(self):
        for role in roles:
            print("Adding role: %s" % role)
            roleModel = Role(**role)
            self.db.session.add(roleModel)
            self.db.session.commit()
