import os
import warnings
from flask import Flask
from flask_cors import CORS
from flask_talisman import Talisman
from smorest_crud import CRUD
from flask_smorest import Api
from dotenv import load_dotenv
from flask_migrate import Migrate
from flask_seeder import FlaskSeeder
from config import db, cache, check_permission
from routes.proxy import blp as ContenidoBlueprint

warnings.filterwarnings(
    "ignore",
    message="Multiple schemas resolved to the name "
)

def create_app(db_url=None):
    load_dotenv()
    app = Flask(__name__)

    force_https_config = os.getenv('FORCE_HTTPS')
    force_https_config = False if force_https_config == 'false' else True
    
    csp = {
        'default-src': ['\'self\'', '*.arkho.io', '*.digital.gob.cl'],
        'frame-ancestors': ['\'self\'', '*.arkho.io', '*.digital.gob.cl']
    }
    hsts = {
        'max-age': 31536000,
        'includeSubDomains': True
    }
    
    talisman = Talisman(app, force_https=force_https_config)
    talisman.x_xss_protection = True
    talisman.content_security_policy = csp
    talisman.strict_transport_security = hsts

    app.config["PROPAGATE_EXCEPTIONS"] = True
    app.config["API_TITLE"] = "Contenido API Services"
    app.config["API_VERSION"] = "v1"
    app.config["OPENAPI_VERSION"] = "3.0.3"
    app.config["OPENAPI_URL_PREFIX"] = "/contenido"
    app.config["OPENAPI_SWAGGER_UI_PATH"] = "/docs"
    app.config["OPENAPI_SWAGGER_UI_URL"] = "https://cdn.jsdelivr.net/npm/swagger-ui-dist/"

    app.config["SQLALCHEMY_DATABASE_URI"] = db_url or os.getenv("DATABASE_URL", "sqlite:///data.db")
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    cache.init_app(app)
    db.init_app(app)

    seeder = FlaskSeeder()
    seeder.init_app(app, db)

    Migrate(app, db)
    CRUD(app)

    api = Api(app)
    check_permission.init_app(app, os.getenv(
        "AUTHORIZER_URL", "http://authorizer:8001"))    
    prefix = "/contenido"
    api.register_blueprint(ContenidoBlueprint, url_prefix=prefix)
    CORS(
        app, 
        origins='*', 
        methods=['GET', 'OPTIONS', 'POST', 'DELETE', 'PATCH'], 
        allow_headers=['Content-Type', 'rut', 'oae', 'perfil'],
        expose_headers=["X-OAE-ID", "X-ROLE-ID"]
    )
    return app