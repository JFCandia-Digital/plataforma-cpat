"""Única factory Flask del monolito CPAT."""

from __future__ import annotations

import backend.shared.log_connector.log_connector  # formato CPAT + hora Chile (devel 897e6b2)
import logging
import os
import hashlib
from datetime import timedelta
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_jwt_extended import JWTManager, get_jwt_identity
from flask_smorest import Api
from flask_talisman import Talisman
from sqlalchemy import event
from backend.shared.db_connector.connector import DbConnector
from backend.shared.jwt_connector.connector import jwtConfigs, verificar_token_en_before_request

from backend.auth_local import bp as auth_local_bp
from backend.swagger_policy import docs_habilitados, install_swagger_aliases, openapi_app_config, talisman_csp
from backend.modules.administracion.routes.administracion import blp as administracion_blp
from backend.modules.auditoria.routes.auditoria import app as auditoria_blp
from backend.modules.autenticacion.config.cache import cache
from backend.modules.autenticacion.routes.autenticacion import blp as autenticacion_blp
from backend.modules.caracterizacion.routes.caracterizacion import blp as caracterizacion_blp
from backend.shared.check_permission import check_permission_ext
from backend.modules.contenido.routes.contenido import app as contenido_blp
from backend.modules.migracion.routes.migracion import blp as migracion_blp
from backend.modules.reporte.config import db as reporte_db
from backend.modules.reporte.routes.reporte import blp as reporte_blp
from backend.modules.transaccion.routes.transaccion import blp as transaccion_blp


def _header_int(nombre):
    valor = (request.headers.get(nombre) or "").strip()
    return int(valor) if valor.isdigit() else None


def fijar_search_path(dbapi_connection, _connection_record):
    # options=-c en la URI es un parámetro de arranque y RDS Proxy lo rechaza.
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("SET search_path TO cpat")
    finally:
        cursor.close()


def create_app():
    load_dotenv()
    app = Flask("backend")
    app.url_map.strict_slashes = False

    # Solo el front (BASE_URL). En cert front y API comparten origen detrás del ALB; en local el front corre en :3000
    front = (os.getenv("BASE_URL") or "").rstrip("/")
    CORS(app, origins=[front] if front else [], methods=["DELETE", "GET", "PATCH", "POST", "PUT", "OPTIONS"])

    force_https = os.getenv("FORCE_HTTPS", "false").lower() == "true"
    Talisman(
        app,
        force_https=force_https,
        strict_transport_security={"max-age": 31536000, "includeSubDomains": True} if force_https else False,
        # CDN + inline de swagger-ui: backend/swagger_policy.py
        content_security_policy=talisman_csp(),
        x_xss_protection=True,
        session_cookie_secure=force_https,
    )

    app.config["PROPAGATE_EXCEPTIONS"] = True
    app.config.update(openapi_app_config())
    jwt_secret = (os.getenv("JWT_SECRET_KEY") or "").strip()

    # Sin valor por defecto en ningún ambiente, local incluido. Una clave aleatoria por proceso no sirve:
    # cada worker de gunicorn tendría la suya (un token de uno falla en el otro) y --reload la cambiaría en
    # cada guardado.
    if not jwt_secret:
        raise RuntimeError(
            "Falta JWT_SECRET_KEY. En local puedes generar una con: "
            'python -c "import secrets; print(secrets.token_urlsafe(32))"'
        )
    if len(jwt_secret.encode("utf-8")) < 32:
        # Deriva una clave de 64 caracteres (64 bytes) desde el valor actual del .env
        # para cumplir RFC 7518 sin exigir que el equipo modifique su archivo .env.
        jwt_secret = hashlib.sha256(jwt_secret.encode("utf-8")).hexdigest()
        logging.getLogger(__name__).warning(
            "JWT_SECRET_KEY tenía menos de 32 bytes: se derivó una clave de 64 bytes automáticamente."
        )

    app.config["JWT_SECRET_KEY"] = jwt_secret

    # El redirect de autenticacion no pasa refresh_token al SPA.
    # app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=4)
    # app.config["JWT_REFRESH_TOKEN_EXPIRES"] = timedelta(hours=4)
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(minutes=20)
    app.config["JWT_REFRESH_TOKEN_EXPIRES"] = timedelta(hours=9)
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        f"postgresql+psycopg2://{os.getenv('DB_USER')}:{os.getenv('DB_PASS')}@"
        f"{os.getenv('DB_HOST')}:{os.getenv('DB_PORT', '5432')}/{os.getenv('DB_DATABASE')}"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    # El proxy cierra al cliente a los 30 minutos. Este motor solo lo usa
    # Reportes, así que la conexión se enfría y la siguiente consulta cae.
    # pre_ping la descarta; recycle la renueva antes del corte.
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_pre_ping": True,
        "pool_recycle": 1200,
    }

    jwt = JWTManager(app)
    jwtConfigs(jwt)

    # Sesiones revocadas por POST /logout o por reuso de un refresh_token (autenticacion.py).
    # Todos los tokens de una sesión llevan el mismo sid; los emitidos antes de sid usan su jti.
    @jwt.token_in_blocklist_loader
    def sesion_revocada(jwt_header, jwt_payload):
        return cache.get(f"sesion_revocada:{jwt_payload.get('sid') or jwt_payload['jti']}") is not None

    cache.init_app(app)
    reporte_db.init_app(app)
    with app.app_context():
        if not event.contains(reporte_db.engine, "connect", fijar_search_path):
            event.listen(reporte_db.engine, "connect", fijar_search_path)
    check_permission_ext.init_app(app)

    api = Api(app)
    api.register_blueprint(administracion_blp)
    api.register_blueprint(caracterizacion_blp)
    api.register_blueprint(transaccion_blp)
    api.register_blueprint(contenido_blp)
    api.register_blueprint(auditoria_blp)
    api.register_blueprint(reporte_blp)
    api.register_blueprint(migracion_blp)
    # PREFIX vacío: rutas /oauth, /auth/callback, /refresh.
    api.register_blueprint(autenticacion_blp, url_prefix=os.getenv("PREFIX") or None)

    # Laptop: POST /auth/local. El handler también responde 404 fuera de local|dev|devel.
    ambiente = os.getenv("ENVIRONMENT", "").lower()
    auth_local_habilitado = ambiente in ("local", "dev", "devel")
    if auth_local_habilitado:
        app.register_blueprint(auth_local_bp)
    install_swagger_aliases(app)

    # Los módulos del legado venían de una VPC y varios endpoints no piden token (o solo lo piden si llega
    # el header rut). Aquí se exige un JWT de acceso en todo, salvo estos endpoints públicos.
    # Por nombre de endpoint y no por path, para no depender de PREFIX.
    endpoints_publicos = {
        # Login ClaveÚnica. /refresh y /logout traen un refresh JWT que valida su propio @jwt_required(refresh=True)
        "autenticacion.UserOAuth",
        "autenticacion.UserOAuthCallback",
        "autenticacion.exchange",
        "autenticacion.refresh",
        "autenticacion.logout",
        # Probes
        "health",
        "ready",
        "static",
        # Notificador: se protege con X-API-Key
        "Caracterizacion.handle_api_notificador",
        "Caracterizacion.obtener_notificaciones_pa_id",
    }
    if auth_local_habilitado:
        endpoints_publicos.add("cpat_auth_local.local_login")
    if docs_habilitados():
        endpoints_publicos.update(
            {
                "api-docs.openapi_swagger_ui",
                "api-docs.openapi_json",
                "swagger_legacy_docs-spec",
                "swagger_legacy_docs-spec_docs",
            }
        )

    @app.before_request
    def exigir_jwt():
        # endpoint None = ruta inexistente: que responda el 404/405 de Flask
        if request.method == "OPTIONS" or request.endpoint is None or request.endpoint in endpoints_publicos:
            return None
        error = verificar_token_en_before_request()
        if error:
            return error
        identidad = get_jwt_identity()
        # Los módulos del legado confían en el header rut: debe ser el del token
        rut = request.headers.get("rut")
        if rut and rut.strip() != identidad:
            return jsonify(message="El rut no corresponde al token.", error="rut_mismatch"), 403
        # perfil y oae también vienen del cliente: deben ser una asignación real del usuario.
        # El administrador (perfil 1) puede consultar cualquier institución.
        for nombre in ("perfil", "oae"):
            valor = (request.headers.get(nombre) or "").strip()
            if valor and not (valor.isascii() and valor.isdigit()):
                return jsonify(message=f"Header {nombre} inválido.", error="header_invalido"), 403
        perfil = _header_int("perfil")
        oae = _header_int("oae")
        with DbConnector() as cursor:
            cursor.execute(
                "select 1 from cpat.usuarios where rut::text = %s and estado is true limit 1",
                (identidad,),
            )
            if cursor.fetchone() is None:
                return jsonify(message="Usuario inactivo o inexistente.", error="usuario_inactivo"), 401
            if perfil is None and oae is None:
                return None
            cursor.execute(
                "select 1 from cpat.usuarios_instituciones_perfiles where rut::text = %s"
                " and (%s::int is null or perfil_id = %s::int)"
                " and (%s::int is null or oae_id = %s::int or perfil_id = 1) limit 1",
                (identidad, perfil, perfil, oae, oae),
            )
            if cursor.fetchone() is None:
                return jsonify(message="Perfil o institución no asignados al usuario.", error="perfil_invalido"), 403
        return None

    @app.get("/sesion/acceso")
    def sesion_acceso():
        # nginx lo consulta antes de servir /reportes. No está en endpoints_publicos:
        # exigir_jwt ya rechazó la petición si el token falta o no vale.
        return "", 204

    @app.get("/health")
    def health():
        return jsonify(status="ok", app="cpat-backend"), 200

    @app.get("/ready")
    def ready():
        # Solo readiness. La liveness sigue en /health, que no depende de la base ni de Valkey.
        try:
            with DbConnector() as cursor:
                cursor.execute("SELECT 1")
            from backend.shared.redis_client import get_redis

            get_redis().ping()
        except Exception as exc:
            logging.getLogger(__name__).warning("ready no disponible: %s", type(exc).__name__)
            return jsonify(status="not-ready", app="cpat-backend"), 503
        return jsonify(status="ready", app="cpat-backend"), 200

    return app
