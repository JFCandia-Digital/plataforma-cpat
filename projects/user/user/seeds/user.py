from flask_seeder import Seeder
from models import UserModel
from config import userId


class User(UserModel):
    def __init__(self, id=None, rut_numero=None, rut_dv=None, email=None, nombres=None, apellido_paterno=None, apellido_materno=None):
        self.id = id
        self.rut_numero = rut_numero
        self.rut_dv = rut_dv
        self.email = email
        self.nombres = nombres
        self.apellido_paterno = apellido_paterno
        self.apellido_materno = apellido_materno

# All seeders inherit from Seeder


users = [
    {
        "id": userId.id,
        "rut_numero": 44444444,
        "rut_dv": "4",
        "email": "mdc@gmail.com",
        "nombres": "Miguel",
        "apellido_paterno": "Cortes",
        "apellido_materno": "Ortiz"
    },
]


class UserSeeder(Seeder):
    def __init__(self, db=None):
        super().__init__(db=db)
        self.priority = 1
    # run() will be called by Flask-Seeder

    def run(self):
        for user in users:
            print("Adding user: %s" % user)
            userModel = User(**user)
            self.db.session.add(userModel)
            self.db.session.commit()
