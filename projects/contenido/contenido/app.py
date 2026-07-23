import os
from flask import Flask
from flask_cors import CORS
from smorest_crud import CRUD
from flask_smorest import Api
from dotenv import load_dotenv
from flask_migrate import Migrate
from flask_seeder import FlaskSeeder
from config import db, cache, check_permission
from routes.contenido import blp as ContenidoBlueprint


import warnings
warnings.filterwarnings(
    "ignore",
    message="Multiple schemas resolved to the name "
)

def create_app(db_url=None):
    app = Flask(__name__)
    load_dotenv()

    """ Exeptions """
    app.config["PROPAGATE_EXCEPTIONS"] = True

    """ Swagger """
    app.config["API_TITLE"] = "Contenido API Services"
    app.config["API_VERSION"] = "v1"
    app.config["OPENAPI_VERSION"] = "3.0.3"
    app.config["OPENAPI_URL_PREFIX"] = "/contenido"
    app.config["OPENAPI_SWAGGER_UI_PATH"] = "/docs"
    app.config["OPENAPI_SWAGGER_UI_URL"] = "https://cdn.jsdelivr.net/npm/swagger-ui-dist/"

    """ Database """
    app.config["SQLALCHEMY_DATABASE_URI"] = db_url or os.getenv(
        "DATABASE_URL", "sqlite:///data.db")
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    """ Cache """
    cache.init_app(app)
    db.init_app(app)

    """ Seeder """
    seeder = FlaskSeeder()
    seeder.init_app(app, db)

    Migrate(app, db)
    CRUD(app)

    api = Api(app)
    check_permission.init_app(app, os.getenv(
        "AUTHORIZER_URL", "http://authorizer:8001"))
    prefix ="/contenido"

    api.register_blueprint(ContenidoBlueprint, url_prefix=prefix)

    CORS(app, expose_headers=["X-OAE-ID", "X-ROLE-ID"])
    return app
