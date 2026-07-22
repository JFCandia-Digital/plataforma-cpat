from flask.views import MethodView
from flask_smorest import Blueprint
from flask_jwt_extended import jwt_required, get_current_user
from flask import jsonify, request
from config import macl
from dto import AuthorizerCheckSchema, UserSchema
import logging
from models import RoleModel

blp = Blueprint("Authorizer", __name__, description="Authorizer Operations")

@blp.route("/")
def get():
    message = "Hello Word, authorizer 1"
    return message, 200

@blp.route("/authorizer")
def get2():
    message = "Hello Word, authorizer 2"
    return message, 200

@blp.route("/")
class AuthorizerCheck(MethodView):
    @jwt_required()
    @blp.arguments(AuthorizerCheckSchema)
    @blp.response(200)
    @blp.response(403)
    def post(self, payload):
        user      = get_current_user()
        oae_id    = request.headers.get('X-OAE-ID')
        role_id   = request.headers.get('X-ROLE-ID')
        found_oae = None
        r_names   = ['super_admin', 'admin_agenda']

        role_db = RoleModel.query.get(role_id)
        if role_db and role_db.name in r_names:
            return jsonify({"message": "Allowed"}), 200

        for oae in user.oae:
            if str(oae.id) == oae_id:
                found_oae = oae
        roles = []
        if found_oae:
            for role in found_oae.roles:
                if str(role.id) == role_id:
                    roles.append(role.name)
        resource = payload["resource"]
        permission = payload["permission"]
        if not macl.check_all(macl, resource, permission, roles):
            return jsonify({"message": "Forbidden"}), 403
        return jsonify({"message": "Allowed"}), 200

@blp.route("/me")
class AuthorizerCheck(MethodView):
    @jwt_required()
    @blp.response(200, UserSchema)
    def get(self):
        current_user = get_current_user()
        return current_user
