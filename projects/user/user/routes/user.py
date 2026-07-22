import logging
from flask import request, jsonify, make_response, send_file
from flask.views import MethodView
from sqlalchemy.exc import SQLAlchemyError
from check_permission import check_permission
from flask_smorest import Blueprint, abort
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum
from config.db import db
from models import UserModel, RoleModel, UsersOaesRoles, UsersOaesRoles, OAEModel
from dto import UserSchema, SetRoleUserOae
import pandas as pd
import os
from sqlalchemy.orm import noload
from sqlalchemy import text
from notifications.auto_notification import send_auto_notification
import uuid
from helpers.utils import get_users


blp = Blueprint("Users", __name__, description="Operations on users")

@blp.route("/entity/user/permission/<string:role_id>")
class UserCollection(MethodView):
    @check_permission(ResourceEnum.USER, f'{ServiceEnum.USER}-{PermissionEnum.READ_ALL}', request)
    #@blp.response(200, UserSchema(many=True))
    def get(self, role_id):
        logging.error(f" ### nuevo endpoint: ###{role_id}")
        result = db.session.execute(
            text("SELECT * FROM public.f_get_role_permission(_role_id := :role_id)"),
            {"role_id": role_id}
        )
        users = result.fetchone()[0]
        db.session.close()
        return users
    
@blp.route("/entity/user")
class UserCollection(MethodView):
    @check_permission(ResourceEnum.USER, f'{ServiceEnum.USER}-{PermissionEnum.READ_ALL}', request)
    #@blp.response(200, UserSchema(many=True))
    def get(self):
        oae_id = request.headers["X-Oae-Id"]
        rol_name = request.headers["X-Rol-Name"]
        list_roles = ["admin_institucional", "usuario_institucional"]
        result = db.session.execute(
            text("SELECT * FROM public.f_get_users(_oae_id := :oae_id, _rol_name := :rol_name)"),
            {"oae_id": oae_id, "rol_name": rol_name}
        )
        users = [dict(zip(result.keys(), row)) for row in result.fetchall()]
        db.session.close()

        if rol_name in list_roles:
            return [
                user for user in users
                if any(
                    role.get("name") in list_roles for oae in user.get("oae", [])
                    for role in oae.get("role", []))
            ]
        return users

    
    @check_permission(ResourceEnum.USER, f'{ServiceEnum.USER}-{PermissionEnum.CREATE}', request)
    @blp.arguments(UserSchema)
    @blp.response(200, UserSchema)
    def post(self, args):
        roles_id_list = args.pop("roles", None)
        oae_id_list   = args.pop("oae", None)
        try:
            #include_deleted sirve para que muestre los eliminados el softdelete
            role_id = uuid.UUID(roles_id_list)
            oae_id  = uuid.UUID(oae_id_list)
            rol = RoleModel.query.filter(RoleModel.id == roles_id_list).first()
            oae = OAEModel.query.filter(OAEModel.id == oae_id_list).first()
            user = db.session.query(UserModel).execution_options(include_deleted=True). \
                filter(UserModel.rut_numero == args["rut_numero"]).one_or_none()
            if not user:
                if rol and oae:
                    user_instance = UserModel(**args)
                    db.session.add(user_instance)
                    db.session.flush()
                    uor_data = {'user_id': user_instance.id, 'oae_id': oae.id, 'role_id': rol.id}
                    uor_instance = UsersOaesRoles(**uor_data)
                    db.session.add(uor_instance)
                    db.session.commit()
                    user_instance.oae = []
                    notification = {'notification_id': "crear_usuario",
                                    'bodyParameters': {"name": user_instance.nombres,"assignment_name": rol.displayName, "institution": oae.descripcion},
                                    'recipients': [user_instance.email]}
                    send_auto_notification(notification)
                    return user_instance
                else:
                    return jsonify({"message": "Oae no encontrada"}), 404

            if not user.deleted_at is None:
                user.deleted_at = None
            user.nombres = args["nombres"]
            user.apellido_paterno = args["apellido_paterno"]
            user.apellido_materno = args["apellido_materno"] if 'apellido_materno' in args else None
            user.cargo = args["cargo"] if 'cargo' in args else None
            user.email = args["email"]
            user.nombres = args["nombres"]
            uor_data = {'user_id': user.id, 'oae_id': oae.id, 'role_id': rol.id}
            uor_instance = UsersOaesRoles(**uor_data)
            db.session.add(uor_instance)
            db.session.commit()
            notification = {'notification_id': "crear_usuario",
                            'bodyParameters': {"name": user.nombres, "assignment_name": rol.displayName, "institution": oae.descripcion},
                            'recipients': [user.email]}
            send_auto_notification(notification)
            return user, 200
        except ValueError:
            return jsonify({"message": "rol o oae no tiene formato requerido"}), 422
        except Exception as e:
            return jsonify({"message": "Ha ocurrido un error en el registro del usuario"}), 500


@blp.route("/entity/user/<string:user_id>")
class UserCollection(MethodView):
    logging.error(f"Head Resource: {ResourceEnum.USER}")
    logging.error(f"Head Permission: {ServiceEnum.USER}-{PermissionEnum.DELETE}")
    @check_permission(ResourceEnum.USER, f'{ServiceEnum.USER}-{PermissionEnum.READ_ONE}', request)
    @blp.response(200, UserSchema)
    def get(self, user_id):
        rol_name = request.headers["X-Rol-Name"]
        return get_users(user_id, rol_name)

    
    @check_permission(ResourceEnum.USER, f'{ServiceEnum.USER}-{PermissionEnum.UPDATE}', request)
    @blp.arguments(UserSchema)
    @blp.response(200, UserSchema)
    def put(self, body, user_id):
        try:
            id = uuid.UUID(user_id)
            user_instance = UserModel.query.get_or_404(id)
            if user_instance:
                user_instance.rut_numero = body["rut_numero"]
                user_instance.rut_dv = body["rut_dv"]
                user_instance.email = body["email"]
                user_instance.nombres = body["nombres"]
                user_instance.apellido_paterno = body["apellido_paterno"]
                user_instance.apellido_materno = body.get("apellido_materno")
                user_instance.cargo = body.get("cargo")
            else:
                return jsonify({"message": "Usuario no encontrado"}), 404
            db.session.commit()
            return user_instance
        except ValueError as e:
            return jsonify({"message": "user_id no tiene el formato requerido"}), 422
        except Exception as e:
            return jsonify({"message": "Ha ocurrido un error en la actualización"}), 500



    @check_permission(ResourceEnum.USER, f'{ServiceEnum.USER}-{PermissionEnum.DELETE}', request)
    def delete(self, user_id):
        try:
            logging.error(f"Resource: {ResourceEnum.USER}")
            logging.error(f"Permission: {ServiceEnum.USER}-{PermissionEnum.DELETE}")
            user_instance = UserModel.query.get_or_404(user_id)
            name  = user_instance.nombres
            email = user_instance.email
            user_instance.delete()
            uor_instance = UsersOaesRoles.query.filter(UsersOaesRoles.user_id == user_instance.id).all()
            for item in uor_instance:
                db.session.delete(item)
            db.session.commit()
            db.session.close()
            notification = {'notification_id': "eliminar_usuario",
                            'bodyParameters': {"name": name, "text": "Usuario"}, "recipients": [email]}
            send_auto_notification(notification)
            return {"message": "Usuario desactivado"}, 204
        except Exception as e:
            logging.error(f"Error Delete User: {e}")
            return {"message": "Error al desactivar usuario"}, 500



@blp.route("/entity/user/oae/<string:oae_id>")
class UserCollection(MethodView):
    @check_permission(ResourceEnum.USER, f'{ServiceEnum.USER}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, UserSchema(many=True))
    def get(self, oae_id):
        try:
            oaes_id_list = []
            oaes = UsersOaesRoles.query.filter(UsersOaesRoles.oae_id==oae_id).all()
            for oae in oaes:
                oaes_id_list.append(oae.user_id)
            return UserModel.query.filter(UserModel.id.in_(oaes_id_list)).all()
        except SQLAlchemyError:
            abort(500, message="An error occurred while getting user.")


@blp.route("/entity/user/download-file")
class UserReport(MethodView):
    @check_permission(ResourceEnum.USER, f'{ServiceEnum.USER}-{PermissionEnum.REPORT_DOWNLOAD}', request)
    def get(self):
        """ Downloads all Users in XLSX format """
        user_data = UserModel.query.all()

        df = pd.DataFrame([user.to_dict_report() for user in user_data])

        excel_file = 'user_data.xlsx'
        df.to_excel(excel_file, index=False)

        response = make_response(send_file(excel_file, as_attachment=True))
        response.headers['Content-Disposition'] = f'attachment; filename={excel_file}'
        response.headers['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'

        try:
            return response
        finally:
            os.remove(excel_file)


@blp.route("/entity/user/oae/role/<string:user_id>")
class UserOaeRole(MethodView):
    @check_permission(ResourceEnum.USER, f'{ServiceEnum.USER}-{PermissionEnum.UPDATE}', request)
    @blp.arguments(SetRoleUserOae)
    def patch(self, body, user_id):
        try:
            user_instance = UserModel.query.get_or_404(user_id)
            item = UsersOaesRoles(
                user_id=user_instance.id,
                role_id=body["role_id"],
                oae_id=body["oae_id"]
            )
            db.session.add(item)
            db.session.commit()
            role = RoleModel.query.get(body['role_id'])
            oae  = OAEModel.query.get(body['oae_id'])
            notification = {'notification_id': "crear_usuario",
                            'bodyParameters': {"name": user_instance.nombres, "assignment_name": role.displayName, "institution": oae.descripcion},
                            'recipients': [user_instance.email]}
            send_auto_notification(notification)
            return jsonify(item.id)
        except Exception as e:
            print (e)
        except SQLAlchemyError:
            abort(500, message="An error occurred while inserting the item.")


    @check_permission(ResourceEnum.USER, f'{ServiceEnum.USER}-{PermissionEnum.DELETE}', request)
    @blp.arguments(SetRoleUserOae)
    def delete(self, body, user_id):
        try:
            if user_id is not None:
                item = UsersOaesRoles.query.filter(
                    UsersOaesRoles.user_id == user_id,
                    UsersOaesRoles.role_id == body["role_id"],
                    UsersOaesRoles.oae_id == body["oae_id"]).first()
                if item:
                    db.session.delete(item)
                    db.session.commit()
                    role_display_name = RoleModel.query.get(item.role_id).displayName
                    oae_description   = OAEModel.query.get(item.oae_id).descripcion
                    text              = f"Perfil: {role_display_name} en la institución {oae_description}"
                    notification = {'notification_id': "eliminar_usuario",
                                    'bodyParameters': {"name": UserModel.query.get(item.user_id).nombres, "text": text}, "recipients": [UserModel.query.get(item.user_id).email]}
                    send_auto_notification(notification)
                    return {"message": "Users rol eliminado"}, 200
                else:
                    return {"message": "relación rol y usuario no encontrada"}, 404
            else:
                return {"message": "User id no definido"}, 400
        except Exception as e:
            print (e)
            abort(500, message="Error al eliminar Rol")


@blp.route("/entity/user/role/<string:rol_id>")
class UserCollection(MethodView):
    @check_permission(ResourceEnum.USER, f'{ServiceEnum.USER}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, UserSchema(many=True))
    def get(self, rol_id=None):
        usuarios = UserModel.query.join(UsersOaesRoles)\
            .filter(UserModel.deleted_at == None, UsersOaesRoles.role_id == rol_id).options(noload('*')).all()
        return usuarios


@blp.route("/entity/user/<string:user_id>/oae/<string:oae_id>")
class UserOaeRole(MethodView):

    @check_permission(ResourceEnum.USER, f'{ServiceEnum.USER}-{PermissionEnum.DELETE}', request)
    def delete(self, user_id, oae_id):
        try:
            oae_id_header = request.headers.get("X-Oae-Id", None)
            if oae_id != oae_id_header:
                return {"message": "oae id rol no coincide con rol del usuario"}, 404

            uor_instance_ = UsersOaesRoles.query.filter(UsersOaesRoles.user_id == user_id,
                                                        UsersOaesRoles.oae_id == oae_id).all()
            if len(uor_instance_) == 0:
                return {"message": "No se encontró el usuario y la oae especificada para eliminar"}, 404

            user_instance = UserModel.query.filter(UserModel.id == user_id)
            user = user_instance.one_or_none()
            if not user:
                return {"message": "Usuario no encontrado"}, 404

            uor_instance = UsersOaesRoles.query.filter(UsersOaesRoles.user_id == user.id).all()
            cantidad_uor = len(uor_instance)
            cantidad_eliminados = 0
            desactivado = False

            for item in uor_instance:
                if str(item.oae_id) == oae_id:
                    db.session.delete(item)
                    cantidad_eliminados += 1

            if cantidad_eliminados == cantidad_uor:
                user.delete()
                desactivado = True

            db.session.commit()
            db.session.close()
            if desactivado:
                return {"message": "Usuario desactivado"}, 204

            return {"message": "Roles para la oae eliminados"}, 200
        except Exception as e:
            logging.error(f"{e}")
            return {"message": "Error al desactivar usuario"}, 500

@blp.route("/entity/users/list/oaes")
class UserCollection(MethodView):
    @check_permission(ResourceEnum.USER, f'{ServiceEnum.USER}-{PermissionEnum.READ_ALL}', request)
    #@blp.response(200, UserSchema(many=True))
    def get(self):
        try:
            result = db.session.execute(
                text("SELECT o.id, o.codigo, o.descripcion FROM public.users_oaes_roles uor JOIN public.oae o on o.id = uor.oae_id GROUP BY o.id, o.codigo, o.descripcion")
            )
            oaes = [dict(zip(result.keys(), row)) for row in result.fetchall()]
            db.session.close()
            return jsonify(oaes), 200
        except Exception as e:
            logging.error(f"{e}")
            return {"message": "Error al desactivar usuario"}, 500


@blp.route("/entity/law/user")
class UserCollection(MethodView):
    @check_permission(ResourceEnum.USER, f'{ServiceEnum.USER}-{PermissionEnum.CREATE}', request)
    @blp.response(200, UserSchema(many=True))
    def post(self):
        try:
            rol_name     = request.headers["X-Rol-Name"]
            request_data = request.get_json()
            users_id     = request_data.get('users', []) if request_data else []
            list_users = []
            if users_id:
                for user_id in users_id:
                    info = get_users(user_id, rol_name)
                    if info: list_users.append(info)
            return list_users
        except Exception as e:
            logging.error(f"Internal server error: {e}")
            return jsonify({"error": "Internal server error"}), 500



@blp.route("/entity/users/count/oae/<string:oae_id>")
class UserCollection(MethodView):
    @check_permission(ResourceEnum.USER, f'{ServiceEnum.USER}-{PermissionEnum.READ_ALL}', request)
    def get(self, oae_id):
        try:
            roles = ['admin_institucional', 'usuario_institucional', 'invitado_general', 'invitado_ministerial']
            query = text("""
                SELECT COUNT(1) 
                FROM public.users_oaes_roles uor
                JOIN public.role r ON uor.role_id = r.id
                WHERE uor.oae_id = :oae_id 
                  AND r.name IN :roles
            """)
            return jsonify(db.session.execute(query, {"oae_id": oae_id, "roles": tuple(roles)}).scalar()), 200
        except Exception as e:
            logging.error(f"Error: {str(e)}")
            return jsonify({"error": "Internal server error"}), 500
