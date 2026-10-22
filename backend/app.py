"""Única factory Flask del monolito CPAT."""

from __future__ import annotations

import backend.shared.log_connector.log_connector  # formato CPAT + hora Chile (devel 897e6b2)
import os
from datetime import timedelta

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_jwt_extended import JWTManager, get_jwt_identity
from flask_smorest import Api
from flask_talisman import Talisman
from backend.shared.jwt_connector.connector import jwtConfigs, verificar_token_en_before_request

from backend.auth_local import bp as auth_local_bp
from backend.swagger_policy import install_swagger_aliases, openapi_app_config, talisman_csp
from backend.modules.administracion.routes.administracion import blp as administracion_blp
from backend.modules.auditoria.routes.auditoria import app as auditoria_blp
from backend.modules.autenticacion.config.cache import cache
from backend.modules.autenticacion.routes.autenticacion import blp as autenticacion_blp
from backend.modules.caracterizacion.routes.caracterizacion import blp as caracterizacion_blp, rutas_sn_validacion_tkn
from backend.shared.check_permission import check_permission_ext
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
        # CDN + inline de swagger-ui: backend/swagger_policy.py
        content_security_policy=talisman_csp(),
        x_xss_protection=True,
        session_cookie_secure=force_https,
    )

    app.config["PROPAGATE_EXCEPTIONS"] = True
    app.config.update(openapi_app_config())
    app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY", "dev")
    # El redirect de autenticacion no pasa refresh_token al SPA.
    #app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=4)
    # app.config["JWT_REFRESH_TOKEN_EXPIRES"] = timedelta(hours=4)
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(minutes=15)
    app.config["JWT_REFRESH_TOKEN_EXPIRES"] = timedelta(hours=9)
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
    check_permission_ext.init_app(app)

    api = Api(app)
    api.register_blueprint(administracion_blp)
    api.register_blueprint(caracterizacion_blp)
    api.register_blueprint(transaccion_blp)
    api.register_blueprint(contenido_blp)
    api.register_blueprint(auditoria_blp)
    api.register_blueprint(reporte_blp)
    api.register_blueprint(migracion_blp)
    # PREFIX vacío: rutas /oauth, /callback/claveunica, /refresh.
    api.register_blueprint(autenticacion_blp, url_prefix=os.getenv("PREFIX") or None)

    app.register_blueprint(auth_local_bp)
    install_swagger_aliases(app)

    # Los módulos del legado confían en el header rut (antes estaban dentro de una VPC).
    # Se exige que coincida con el rut firmado en el JWT de acceso.
    # /refresh trae un refresh JWT: verificar_token_en_before_request solo acepta access
    # y devolvería 401 invalid_token si el cliente también manda el header rut.
    rutas_sin_access = {
        "/refresh",
        "/auth/exchange",
        "/auth/local",
        "/oauth",
        "/callback/claveunica",
        "/health",
        "/ready",
    }

    @app.before_request
    def validar_rut_contra_jwt():
        rut = request.headers.get("rut")
        path = request.path.rstrip("/") or "/"
        if not rut or path in rutas_sn_validacion_tkn or path in rutas_sin_access:
            return None
        error = verificar_token_en_before_request()
        if error:
            return error
        if rut.strip() != get_jwt_identity():
            return jsonify(message="El rut no corresponde al token.", error="rut_mismatch"), 403
        return None

    @app.get("/health")
    def health():
        return jsonify(status="ok", app="cpat-api"), 200

    @app.get("/ready")
    def ready():
        return jsonify(status="ready", app="cpat-api"), 200

    return app
