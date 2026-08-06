from datetime import timedelta
import os

from flask import Flask
from flask_smorest import Api
from flask_jwt_extended import JWTManager
#from flask_migrate import Migrate
from dotenv import load_dotenv
from config import db, cache
#, jwtConfigs
from routes.administracion import blp as administracion_blueprint
from routes.usuario import blp as usuario_blueprint


def create_app(db_url=None):
    app = Flask(__name__)
    load_dotenv()

    app.config["PROPAGATE_EXCEPTIONS"] = True
    app.config["API_TITLE"] = "Flask Sample REST API"
    app.config["API_VERSION"] = "v1"
    app.config["OPENAPI_VERSION"] = "3.0.3"
    app.config["OPENAPI_URL_PREFIX"] = "/"
    app.config["OPENAPI_SWAGGER_UI_PATH"] = "/docs"
    app.config["OPENAPI_SWAGGER_UI_URL"] = "https://cdn.jsdelivr.net/npm/swagger-ui-dist/"
    app.config["SQLALCHEMY_DATABASE_URI"] = db_url or os.getenv(
        "DATABASE_URL", "sqlite:///data.db")
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    cache.init_app(app)
    db.init_app(app)

    #Migrate(app, db)
    api = Api(app)

    app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY")
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=1)
    jwt = JWTManager(app)

    #jwtConfigs(jwt)

    api.register_blueprint(administracion_blueprint, url_prefix=os.getenv("PREFIX"))
    api.register_blueprint(usuario_blueprint, url_prefix=os.getenv("PREFIX"))

    return app
