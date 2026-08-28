import os
from config import db
from flask import Flask
from flask_smorest import Api
from dotenv import load_dotenv
from flask_migrate import Migrate
from routes.migracion import blp as MigracionBlueprint


def create_app():
    app = Flask(__name__)

    load_dotenv()

    app.config["PROPAGATE_EXCEPTIONS"] = True
    app.config["API_TITLE"] = "Migracion API Services"
    app.config["API_VERSION"] = "v1"
    app.config["OPENAPI_VERSION"] = "3.0.3"
    app.config["OPENAPI_URL_PREFIX"] = "/migracion"
    app.config["OPENAPI_SWAGGER_UI_PATH"] = "/docs"
    app.config["OPENAPI_SWAGGER_UI_URL"] = "https://cdn.jsdelivr.net/npm/swagger-ui-dist/"
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        f"postgresql+psycopg2://{os.getenv('DB_USER')}:{os.getenv('DB_PASS')}@"
        f"{os.getenv('DB_HOST')}:{os.getenv('DB_PORT', '5432')}/{os.getenv('DB_DATABASE')}"
        "?options=-csearch_path%%3Dcpat"
    )

    db.init_app(app)
    Migrate(app, db)
    api = Api(app)
    api.register_blueprint(MigracionBlueprint, url_prefix=os.getenv("PREFIX"))
    return app