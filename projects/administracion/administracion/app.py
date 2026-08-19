from datetime import timedelta
import os
from flask import Flask
from flask_cors import CORS
from flask_smorest import Api
from flask_talisman import Talisman
from flask_jwt_extended import JWTManager
from dotenv import load_dotenv
from config import db, cache
from routes.administracion import app as administracion_blueprint
from routes.usuario import blp as usuario_blueprint
from routes.periodo import blp as periodos_blueprint


def create_app(db_url=None):
    app = Flask(__name__)
    load_dotenv()

    CORS(app, origins='*', methods=['DELETE', 'GET', 'PATCH', 'POST', 'PUT'])

    #CONFIGURACION TALISMAN
    app.url_map.strict_slashes = False
    force_https = os.getenv("FORCE_HTTPS", 'true')
    force_https_config = force_https
    force_https_config = False if force_https_config == 'false' else True
    talisman = Talisman(app, force_https=force_https_config)

    # Content Security Policy (CSP) Header
    csp = {
        'default-src': [
            '\'self\'',
            '*.digital.gob.cl',
            *(["http://localhost:*", "http://127.0.0.1:*"] if not force_https else []),
        ],
        'frame-ancestors': [
            '\'self\'',
            '*.digital.gob.cl'
        ]
    }

    # HTTP Strict Transport Security (HSTS) Header
    hsts = {
        'max-age': 31536000,
        'includeSubDomains': True
    }
    # Enforce HTTPS and other headers
    talisman.x_xss_protection = True

    # Add the headers to Talisman
    talisman.content_security_policy = csp
    talisman.strict_transport_security = hsts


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

    #app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY")
    #app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=1)
    #jwt = JWTManager(app)

    api.register_blueprint(administracion_blueprint, url_prefix=os.getenv("PREFIX"))
    api.register_blueprint(usuario_blueprint, url_prefix=os.getenv("PREFIX"))
    api.register_blueprint(periodos_blueprint, url_prefix=os.getenv("PREFIX"))

    return app
