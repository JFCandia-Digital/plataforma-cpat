from flask_seeder import Seeder
from models import UsersOaesRoles as UsersOaesRolesModel
from config import roleId, userId


class UsersOaesRoles(UsersOaesRolesModel):
    def __init__(self, role_id=None, user_id=None):
        self.role_id = role_id
        self.user_id = user_id

# All seeders inherit from Seeder


user_roles = [
    {"role_id": roleId.role_super_admin, "user_id": userId.id},
]


class UserRolesPermissionSeder(Seeder):
    def __init__(self, db=None):
        super().__init__(db=db)
        self.priority = 3
    # run() will be called by Flask-Seeder

    def run(self):
        for user_role in user_roles:
            print("Adding user_role: %s" %
                  user_role)
            userRoleModel = UsersOaesRoles(
                **user_role)
            self.db.session.add(userRoleModel)
            self.db.session.commit()
