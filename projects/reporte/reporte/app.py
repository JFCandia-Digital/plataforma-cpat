import os
from flask import Flask
from flask_cors import CORS
from flask_smorest import Api
from dotenv import load_dotenv
from datetime import timedelta
from dotenv import load_dotenv
from flask_jwt_extended import JWTManager
from routes.reporte import blp as ReporteBlueprint
from config.extensions import ma
from config import cache, db

def create_app(db_url=None):
    app = Flask(__name__)

    if os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        try:
            debugpy.listen(("0.0.0.0", 5687))
            print("--- Debugger escuchando en 0.0.0.0:5687 ---")
        except Exception:
            pass


    load_dotenv()
    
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
    app.config["SQLALCHEMY_DATABASE_URI"] = db_url or os.getenv("DATABASE_URL", "")
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    cache.init_app(app)
    db.init_app(app)
    ma.init_app(app)
    api = Api(app)
    api.register_blueprint(ReporteBlueprint, url_prefix=os.getenv("PREFIX"))

    #CORS(app,origins='*',methods=['GET', 'OPTIONS', 'POST', 'DELETE', 'PATCH', 'PUT'])
    #CORS(app, resources={r'/*': {'origins': app.config['ALLOWED_HOSTS'], 'send_wildcard': 'False', 'methods': ['GET', 'OPTIONS']}})
    #CORS(app,origins='*', methods=['GET', 'OPTIONS'])
    return app
    
