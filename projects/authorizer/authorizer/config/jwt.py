from flask import jsonify
from models import UserModel, UsersOaesRoles, RoleModel, OAEModel, PermissionModel
from config import db
from sqlalchemy import text, func
from sqlalchemy.orm import noload
from datetime import datetime
import uuid


def jwtConfigs(jwt):
    # here define callback function which returns current user model
    @jwt.user_lookup_loader
    def user_lookup_callback(_jwt_header, jwt_data):
        #  callback for fetching authenticated user from db
        identity = jwt_data["sub"]
        resultado = db.session.execute(text("SELECT * FROM public.f_get_users(_user_id := :user_id)"), {"user_id": identity})
        usuarios = [dict(zip(resultado.keys(), row)) for row in resultado.fetchall()]
        db.session.close()
        usuario = None
        for item_usuario in usuarios:
            oaes = item_usuario["oae"]
            item_usuario.pop("oae")
            usuario = UserModel(**item_usuario)
            oae_list = []

            for item in oaes:
                role = item["role"]
                item.pop("role")
                item["fecha_cambio"] = item["fecha_cambio"]
                item["fecha_fin"] = item["fecha_fin"]
                item["fecha_inicio"] = item["fecha_inicio"]
                item["created_at"] = None if item["created_at"] is None else datetime.fromisoformat(item["created_at"])
                item["update_at"] = None if item["update_at"] is None else datetime.fromisoformat(item["update_at"])
                item["deleted_at"] = None if item["deleted_at"] is None else datetime.fromisoformat(item["deleted_at"])
                oae = OAEModel(**item)
                roles_list = []
                for item_role in role:
                    permision = [] if item_role["permissions"] is None else item_role["permissions"]
                    item_role.pop("permissions")
                    item_role.pop("role_id")
                    item_role["created_at"] = None if item_role["created_at"] is None\
                        else datetime.fromisoformat(item_role["created_at"])
                    item_role["update_at"] = None if item_role["update_at"] is None\
                        else datetime.fromisoformat(item_role["update_at"])
                    item_role["deleted_at"] = None if item_role["deleted_at"] is None\
                        else datetime.fromisoformat(item_role["deleted_at"])
                    roles = RoleModel(**item_role)
                    permisos_list = []
                    for item_permisos in permision:
                        #item_permisos["resource_id"] = uuid.UUID(item_permisos["resource_id"])
                        item_permisos["created_at"] = None if item_permisos["created_at"] is None else\
                            datetime.fromisoformat(item_permisos["created_at"])
                        item_permisos["update_at"] = None if item_permisos["update_at"] is None else\
                            datetime.fromisoformat(item_permisos["update_at"])
                        item_permisos["deleted_at"] = None if item_permisos["deleted_at"] is None else\
                            datetime.fromisoformat(item_permisos["deleted_at"])
                        permiso = PermissionModel(**item_permisos)
                        permisos_list.append(permiso)
                    roles.permissions = permisos_list
                    roles_list.append(roles)
                oae.roles = roles_list
                oae_list.append(oae)
            usuario.oae = oae_list
        return usuario


    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return (
            jsonify({"message": "The token has expired.",
                    "error": "token_expired"}),
            401,
        )

    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return (
            jsonify(
                {"message": "Signature verification failed.", "error": "invalid_token"}
            ),
            401,
        )

    @jwt.needs_fresh_token_loader
    def token_not_fresh_callback(jwt_header, jwt_payload):
        return (
            jsonify(
                {
                    "description": "The token is not fresh.",
                    "error": "fresh_token_required",
                }
            ),
            401,
        )

    @jwt.unauthorized_loader
    def missing_token_callback(error='Request does not contain an access token.'):
        return (
            jsonify(
                {
                    "description": error,
                    "error": "unauthorized",
                }
            ),
            401,
        )
    return
