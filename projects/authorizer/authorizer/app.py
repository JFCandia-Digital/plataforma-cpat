import logging
import os
from datetime import timedelta
from flask_cors import CORS
from sqlalchemy import text
from flask import Flask, request
from flask_smorest import Api
from flask_jwt_extended import JWTManager

from dotenv import load_dotenv
from logger.logger import get_logger

from config import db, cache, jwtConfigs, macl
from routes.authorizer import blp as AuthorizerBlueprint


def create_app(db_url=None):
    app = Flask(__name__)
    load_dotenv()

    app.config["PROPAGATE_EXCEPTIONS"] = True
    app.config["API_TITLE"] = "Flask Sample REST API"
    app.config["API_VERSION"] = "v1"
    app.config["OPENAPI_VERSION"] = "3.0.3"
    app.config["OPENAPI_URL_PREFIX"] = "/authorizer"
    app.config["OPENAPI_SWAGGER_UI_PATH"] = "/docs"
    app.config["OPENAPI_SWAGGER_UI_URL"] = "https://cdn.jsdelivr.net/npm/swagger-ui-dist/"
    app.config["SQLALCHEMY_DATABASE_URI"] = db_url or os.getenv(
        "DATABASE_URL", "sqlite:///data.db")
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    cache.init_app(app)
    db.init_app(app)
    CORS(app, expose_headers=["X-OAE-ID", "X-ROLE-ID"])
    get_logger("sqlalchemy.engine", level=20)

    api = Api(app)
    app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY")
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=1)
    jwt = JWTManager(app)

    jwtConfigs(jwt)

    api.register_blueprint(AuthorizerBlueprint, url_prefix="/authorizer")

    print(app.url_map)

    @app.before_request
    def before_request():
        ACL_CONFIG = acl_config(app)
        macl(app)
        macl.load_from_dict(macl, ACL_CONFIG)
    return app


def acl_config(app):
    with app.app_context():
        roles = set([])
        struct = {}
        grants = {}

        sql = text(
            "select ro.name as role, r.name as resource, p.action as permission from roles_permissions rp INNER JOIN"
            " role ro on ro.id = rp.role_id and ro.deleted_at is null INNER JOIN permission p on "
            "p.id = rp.permission_id and p.deleted_at is null INNER JOIN resource r on r.id = p.resource_id "
            "and r.deleted_at is null"
        )
        result = db.session.execute(sql)
        for row in result:
            role_name = row[0]
            roles.add(role_name)
            resource = row[1]
            permission = row[2]
            if grants.get(role_name) is None:
                grants[role_name] = {}
            if grants[role_name].get(resource) is None:
                grants[role_name][resource] = []
            if struct.get(resource) is None:
                struct[resource] = []
            if permission not in struct[resource]:
                struct[resource].append(permission)
            grants[role_name][resource].append(permission)

        roles = list(roles)
        return {
            "roles": roles,
            "struct": struct,
            "grants": grants
        }
