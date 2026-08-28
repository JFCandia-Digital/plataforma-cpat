import os
from flask import Flask
from flask_cors import CORS
from flask_smorest import Api
from dotenv import load_dotenv
from flask_talisman import Talisman
from routes.reporte import blp as ReporteBlueprint
from config import db 

def create_app():
    app = Flask(__name__)
    load_dotenv()

    app.url_map.strict_slashes = False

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

    if os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        try:
            debugpy.listen(("0.0.0.0", 5687))
            print("--- Debugger escuchando en 0.0.0.0:5687 ---")
        except Exception:
            pass

    CORS(
        app,
        resources={r"/*": {"origins": "*"}},
        allow_headers=["*"],  
        methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"]
    )

    app.config["PROPAGATE_EXCEPTIONS"] = True
    app.config["API_TITLE"] = "Reporte API Services"
    app.config["API_VERSION"] = "v1"
    app.config["OPENAPI_VERSION"] = "3.0.3"
    app.config["OPENAPI_URL_PREFIX"] = "/reporte"
    app.config["OPENAPI_SWAGGER_UI_PATH"] = "/docs"
    app.config["OPENAPI_SWAGGER_UI_URL"] = "https://cdn.jsdelivr.net/npm/swagger-ui-dist/"
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        f"postgresql+psycopg2://{os.getenv('DB_USER')}:{os.getenv('DB_PASS')}@"
        f"{os.getenv('DB_HOST')}:{os.getenv('DB_PORT', '5432')}/{os.getenv('DB_DATABASE')}"
        "?options=-csearch_path%3Dcpat"
    )
    
    api = Api(app)
    db.init_app(app)
    api.register_blueprint(ReporteBlueprint, url_prefix=os.getenv("PREFIX"))

    return app
    
