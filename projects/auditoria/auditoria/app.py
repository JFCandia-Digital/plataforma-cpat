import os
from flask import Flask
from flask_cors import CORS
#from smorest_crud import CRUD
from flask_smorest import Api
from dotenv import load_dotenv
#from flask_migrate import Migrate
#from flask_seeder import FlaskSeeder
#from config import db, cache
from routes.proxy import blp as AuditoriaBlueprint
from flask_talisman import Talisman


import warnings
warnings.filterwarnings(
    "ignore",
    message="Multiple schemas resolved to the name "
)

def create_app(db_url=None):
    app = Flask(__name__)
    load_dotenv()

    force_https_config = False if os.getenv('FORCE_HTTPS') == 'false' else True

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
    )
    """ Exeptions """
    app.config["PROPAGATE_EXCEPTIONS"] = True

    """ Swagger """
    app.config["API_TITLE"] = "Auditoria API Services"
    app.config["API_VERSION"] = "v1"
    app.config["OPENAPI_VERSION"] = "3.0.3"
    app.config["OPENAPI_URL_PREFIX"] = "/auditoria"
    app.config["OPENAPI_SWAGGER_UI_PATH"] = "/docs"
    app.config["OPENAPI_SWAGGER_UI_URL"] = "https://cdn.jsdelivr.net/npm/swagger-ui-dist/"

    """ Database """
    app.config["SQLALCHEMY_DATABASE_URI"] = db_url or os.getenv(
        "DATABASE_URL", "sqlite:///data.db")
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    """ Cache """
    #cache.init_app(app)
    #db.init_app(app)

    """ Seeder """
    #seeder = FlaskSeeder()
    #seeder.init_app(app, db)

    #Migrate(app, db)
    #CRUD(app)

    api = Api(app)
    #check_permission.init_app(app)
    prefix ="/auditoria"
    api.register_blueprint(AuditoriaBlueprint, url_prefix=prefix)

    CORS(app,resources={r"/api/*": {'origins': 'https://cpat-dev.arkho.io'}}, methods=['GET','OPTIONS'])

    return app