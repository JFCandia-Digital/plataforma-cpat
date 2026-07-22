import os

from flask import Flask
from flask_smorest import Api
from flask_cors import CORS
from smorest_crud import CRUD
from flask_migrate import Migrate
from flask_seeder import FlaskSeeder
from dotenv import load_dotenv
from config import db, cache, check_permission
from routes.user import blp as UserBlueprint
from routes.role import blp as RoleBlueprint
from routes.massive_load import blp as MassiveLoadBlueprint
from routes.oae import blp as OAEBlueprint
from routes.permission import blp as PermissionBlueprint
from routes.resource import blp as ResourceBlueprint
from routes.notifications import blp as NotificationsBlueprint



def create_app(db_url=None):
    app = Flask(__name__)
    load_dotenv()

    """ Exeptions """
    app.config["PROPAGATE_EXCEPTIONS"] = True

    """ Swagger """
    app.config["API_TITLE"] = "User API Services"
    app.config["API_VERSION"] = "v1"
    app.config["OPENAPI_VERSION"] = "3.0.3"
    app.config["OPENAPI_URL_PREFIX"] = "/"
    app.config["OPENAPI_SWAGGER_UI_PATH"] = "/docs"
    app.config["OPENAPI_SWAGGER_UI_URL"] = "https://cdn.jsdelivr.net/npm/swagger-ui-dist/"

    """ Database """
    app.config["SQLALCHEMY_DATABASE_URI"] = db_url or os.getenv("DATABASE_URL", "sqlite:///data.db")
    app.config['SQLALCHEMY_BINDS'] = {'db2': os.getenv("DATABASE_URL_FOLLOW")}
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    """ Cache """
    cache.init_app(app)

    db.init_app(app)

    """ Seeder """
    seeder = FlaskSeeder()
    seeder.init_app(app, db)

    Migrate(app, db)
    CRUD(app)
    CORS(app, expose_headers=["X-OAE-ID", "X-ROLE-ID"])
    api = Api(app)
    check_permission.init_app(app, os.getenv(
        "AUTHORIZER_URL", "http://authorizer:8001"))
    api.register_blueprint(UserBlueprint, url_prefix="/user")
    api.register_blueprint(RoleBlueprint, url_prefix="/user")
    api.register_blueprint(MassiveLoadBlueprint, url_prefix="/user")
    api.register_blueprint(OAEBlueprint, url_prefix="/user")
    api.register_blueprint(PermissionBlueprint, url_prefix="/user")
    api.register_blueprint(ResourceBlueprint, url_prefix="/user")
    api.register_blueprint(NotificationsBlueprint, url_prefix="/user")


    return app
