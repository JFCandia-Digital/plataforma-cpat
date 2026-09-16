"""Única factory Flask del monolito CPAT."""

from __future__ import annotations

import log_connector.log_connector  # formato CPAT + hora Chile (devel 897e6b2)
import os
from datetime import timedelta

from dotenv import load_dotenv
from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_smorest import Api
from flask_talisman import Talisman
from jwt_connector.connector import jwtConfigs

from backend.auth_local import bp as auth_local_bp
from backend.modules.administracion.routes.administracion import blp as administracion_blp
from backend.modules.auditoria.routes.auditoria import app as auditoria_blp
from backend.modules.autenticacion.config.cache import cache
from backend.modules.autenticacion.routes.autenticacion import blp as autenticacion_blp
from backend.modules.caracterizacion.routes.caracterizacion import blp as caracterizacion_blp
from backend.modules.contenido.config import check_permission
from backend.modules.contenido.routes.contenido import app as contenido_blp
from backend.modules.migracion.routes.migracion import blp as migracion_blp
from backend.modules.reporte.config import db as reporte_db
from backend.modules.reporte.routes.reporte import blp as reporte_blp
from backend.modules.transaccion.routes.transaccion import blp as transaccion_blp


def create_app():
    load_dotenv()
    app = Flask("backend")
    app.url_map.strict_slashes = False

    CORS(app, origins="*", methods=["DELETE", "GET", "PATCH", "POST", "PUT", "OPTIONS"])

    force_https = os.getenv("FORCE_HTTPS", "false").lower() == "true"
    Talisman(
        app,
        force_https=force_https,
        strict_transport_security={"max-age": 31536000, "includeSubDomains": True}
        if force_https
        else False,
        content_security_policy={
            "default-src": ["'self'", "*.digital.gob.cl"],
            "frame-ancestors": ["'self'", "*.digital.gob.cl"],
        },
        x_xss_protection=True,
        session_cookie_secure=force_https,
    )

    app.config["PROPAGATE_EXCEPTIONS"] = True
    app.config["API_TITLE"] = "CPAT API"
    app.config["API_VERSION"] = "v1"
    app.config["OPENAPI_VERSION"] = "3.0.3"
    # Mismo contrato que projects/autenticacion en devel: Swagger UI en /docs.
    app.config["OPENAPI_URL_PREFIX"] = "/"
    app.config["OPENAPI_SWAGGER_UI_PATH"] = "/docs"
    app.config["OPENAPI_SWAGGER_UI_URL"] = "https://cdn.jsdelivr.net/npm/swagger-ui-dist/"
    app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY", "dev")
    # El redirect de autenticacion (devel) no pasa refresh_token al SPA.
    # Extracto y justificación: docs/devel-es-la-ley.md § JWT de 4 horas.
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=4)
    app.config["JWT_REFRESH_TOKEN_EXPIRES"] = timedelta(hours=4)
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        f"postgresql+psycopg2://{os.getenv('DB_USER')}:{os.getenv('DB_PASS')}@"
        f"{os.getenv('DB_HOST')}:{os.getenv('DB_PORT', '5432')}/{os.getenv('DB_DATABASE')}"
        "?options=-csearch_path%3Dcpat"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    jwt = JWTManager(app)
    jwtConfigs(jwt)
    cache.init_app(app)
    reporte_db.init_app(app)
    check_permission.init_app(app)

    api = Api(app)
    api.register_blueprint(administracion_blp)
    api.register_blueprint(caracterizacion_blp)
    api.register_blueprint(transaccion_blp)
    api.register_blueprint(contenido_blp)
    api.register_blueprint(auditoria_blp)
    api.register_blueprint(reporte_blp)
    api.register_blueprint(migracion_blp)
    # PREFIX vacío: docs/devel-es-la-ley.md § PREFIX. Rutas /oauth, /callback/claveunica, /refresh.
    api.register_blueprint(autenticacion_blp, url_prefix=os.getenv("PREFIX") or None)

    app.register_blueprint(auth_local_bp)

    @app.get("/health")
    def health():
        return jsonify(status="ok", app="cpat-api"), 200

    @app.get("/ready")
    def ready():
        return jsonify(status="ready", app="cpat-api"), 200

    return app
