import os

from flask import Flask
from flask_smorest import Api
from flask_migrate import Migrate
from dotenv import load_dotenv
from logger.logger import get_logger
from config import db, cache, check_permission
from flask_celery import create_celery
from routes.document import blp as DocumentBlueprint


def create_app(db_url=None):
    app = Flask(__name__)
    load_dotenv()

    """ Exeptions """
    app.config["PROPAGATE_EXCEPTIONS"] = True

    """ Swagger """
    app.config["API_TITLE"] = "Document API Services"
    app.config["API_VERSION"] = "v1"
    app.config["OPENAPI_VERSION"] = "3.0.3"
    app.config["OPENAPI_URL_PREFIX"] = "/"
    app.config["OPENAPI_SWAGGER_UI_PATH"] = "/docs"
    app.config["OPENAPI_SWAGGER_UI_URL"] = "https://cdn.jsdelivr.net/npm/swagger-ui-dist/"

    """ Database """
    app.config["SQLALCHEMY_DATABASE_URI"] = db_url or os.getenv(
        "DATABASE_URL", "sqlite:///data.db")
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    """ S3 """
    app.config['S3_BUCKET'] = os.getenv("S3_BUCKET")
    app.config['S3_KEY'] = os.getenv("S3_KEY")
    app.config['S3_SECRET'] = os.getenv("S3_SECRET")
    app.config['S3_LOCATION'] = os.getenv("S3_LOCATION")

    """ Cache """
    cache.init_app(app)

    db.init_app(app)
    migrate = Migrate(app, db)
    api = Api(app)
    check_permission.init_app(app, os.getenv(
        "AUTHORIZER_URL", "http://authorizer:8001"))
    app.celery_app = create_celery()
    api.register_blueprint(DocumentBlueprint)

    logger = get_logger(__name__)
    logger.info("Hello project Document!")

    return app


app = create_app()
celery = app.celery_app
