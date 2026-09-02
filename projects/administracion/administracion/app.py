from datetime import timedelta
import os
from flask import Flask
from flask_cors import CORS
from flask_smorest import Api
from flask_talisman import Talisman
from flask_jwt_extended import JWTManager, jwt_required
from dotenv import load_dotenv
from routes.administracion import blp as administracion_blueprint
from jwt_connector.connector import jwtConfigs


def create_app(db_url=None):
    app = Flask(__name__)
    app.url_map.strict_slashes = False
    load_dotenv()
    CORS(app, origins='*', methods=['DELETE', 'GET', 'PATCH', 'POST', 'PUT'])

    #CONFIGURACION TALISMAN
    app.url_map.strict_slashes = False
    force_https = os.getenv("FORCE_HTTPS", 'true')
    force_https_config = force_https
    force_https_config = False if force_https_config == 'false' else True
    talisman = Talisman(app, force_https=force_https_config)

    # Content Security Policy (CSP) Header
    csp_desarrollo = {
        'default-src': ["'self'", '*.digital.gob.cl'],
        'frame-ancestors': ["'self'", '*.digital.gob.cl'],
        'script-src': ["'self'", 'https://cdn.jsdelivr.net', "'unsafe-inline'", "'unsafe-eval'"],
        'style-src': ["'self'", 'https://cdn.jsdelivr.net', "'unsafe-inline'"],
        'img-src': ["'self'", 'data:', 'https://cdn.jsdelivr.net'],
        'connect-src': ["'self'", 'https://cdn.jsdelivr.net']
    }

    csp_produccion = {
        'default-src': ["'self'", "*.digital.gob.cl"],
        'frame-ancestors': ["'self'", "*.digital.gob.cl"],
        'script-src': ["'self'", "https://cdn.jsdelivr.net"],
        'style-src': ["'self'", "https://cdn.jsdelivr.net"],
        'img-src': ["'self'", "data:", "https://cdn.jsdelivr.net"],
        'connect-src': ["'self'", "https://cdn.jsdelivr.net"]
    }

    csp = csp_produccion if force_https_config else csp_desarrollo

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
    app.config["API_TITLE"] = "Documentación api administración"
    app.config["API_VERSION"] = "v1"
    app.config["OPENAPI_VERSION"] = "3.0.3"
    app.config["OPENAPI_JSON_PATH"] = "openapi.json"
    app.config["OPENAPI_URL_PREFIX"] = "/"
    app.config["OPENAPI_SWAGGER_UI_PATH"] = "/docs"
    app.config["OPENAPI_SWAGGER_UI_URL"] = "https://cdn.jsdelivr.net/npm/swagger-ui-dist/"

    app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY")
    jwt = JWTManager(app)
    jwtConfigs(jwt)

    api = Api(app)

    api.register_blueprint(administracion_blueprint, url_prefix=os.getenv("PREFIX"))

    return app
