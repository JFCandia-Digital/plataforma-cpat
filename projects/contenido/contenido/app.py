import os
import warnings
from flask import Flask
from flask_cors import CORS
from flask_smorest import Api
from dotenv import load_dotenv
from config import check_permission
#from flask_talisman import Talisman
from routes.contenido import app as ContenidoBlueprint

warnings.filterwarnings(
    "ignore",
    message="Multiple schemas resolved to the name "
)

def create_app(db_url=None):
    load_dotenv()
    app = Flask(__name__)
    app.url_map.strict_slashes = False

    '''force_https_config = False if os.getenv('FORCE_HTTPS') == 'false' else True
    
    csp = {
        'default-src': ['\'self\'', '*.arkho.io', '*.digital.gob.cl'],
        'frame-ancestors': ['\'self\'', '*.arkho.io', '*.digital.gob.cl']
    }

    hsts = {
        'max-age': 31536000,
        'includeSubDomains': True
    }
    
    talisman = Talisman(
        app,
        force_https=force_https_config,   
        strict_transport_security=hsts if force_https_config else False,
        content_security_policy=csp,
        x_xss_protection=True,
        session_cookie_secure=force_https_config
    )'''

    app.config["PROPAGATE_EXCEPTIONS"] = True
    app.config["API_TITLE"] = "Contenido API Services"
    app.config["API_VERSION"] = "v1"
    app.config["OPENAPI_VERSION"] = "3.0.3"
    app.config["OPENAPI_URL_PREFIX"] = "/contenido"
    app.config["OPENAPI_SWAGGER_UI_PATH"] = "/docs"
    app.config["OPENAPI_SWAGGER_UI_URL"] = "https://cdn.jsdelivr.net/npm/swagger-ui-dist/"

    app.config["SQLALCHEMY_DATABASE_URI"] = db_url or os.getenv("DATABASE_URL", "sqlite:///data.db")
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    api = Api(app)
    check_permission.init_app(app)    
    api.register_blueprint(ContenidoBlueprint, url_prefix=os.getenv("PREFIX"))

    '''CORS(
        app, 
        origins='*', 
        methods=['GET', 'OPTIONS', 'POST', 'DELETE', 'PATCH'], 
        allow_headers=['Content-Type', 'Authorization', 'Rut', 'Oae', 'Perfil', 'Referer'],
        expose_headers=["X-OAE-ID", "X-ROLE-ID"]
        )'''

    CORS(app,origins='*',methods=['GET', 'OPTIONS', 'POST', 'DELETE', 'PATCH', 'PUT'])


    
    return app