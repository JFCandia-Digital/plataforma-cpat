import os
from flask import Flask
from flask_cors import CORS
from flask_smorest import Api
from datetime import timedelta
from dotenv import load_dotenv
from config import db, cache
from flask_jwt_extended import JWTManager
from routes.reporte import blp as ReporteBlueprint

def create_app(db_url=None):
    app = Flask(__name__)
    load_dotenv()
    CORS(app)
    
    app.config["PROPAGATE_EXCEPTIONS"] = True
    app.config["API_TITLE"] = "Flask Sample REST API"
    app.config["API_VERSION"] = "v1"
    app.config["OPENAPI_VERSION"] = "3.0.3"
    app.config["OPENAPI_URL_PREFIX"] = "/"
    app.config["OPENAPI_SWAGGER_UI_PATH"] = "/docs"
    app.config["OPENAPI_SWAGGER_UI_URL"] = "https://cdn.jsdelivr.net/npm/swagger-ui-dist/"
    app.config["SQLALCHEMY_DATABASE_URI"] = db_url or os.getenv("DATABASE_URL", "")
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    cache.init_app(app)
    db.init_app(app)
    api = Api(app)
    api.register_blueprint(ReporteBlueprint, url_prefix=os.getenv("PREFIX"))

    return app
