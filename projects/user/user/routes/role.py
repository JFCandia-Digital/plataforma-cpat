from flask import request, jsonify, make_response, send_file
from flask.views import MethodView
from sqlalchemy.exc import SQLAlchemyError
from check_permission import check_permission
from flask_smorest import Blueprint, abort
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum
from config.db import db
from models import RoleModel, PermissionModel, RolesPermissions, ResourceModel
from dto import RoleSchema, RoleDumpSchema
from sqlalchemy.orm import noload
from sqlalchemy import text, func
import pandas as pd
import os


blp = Blueprint("Role", __name__, description="Role")

@blp.route("/entity/role")
class RoleCollection(MethodView):
    @check_permission(ResourceEnum.ROLE, f'{ServiceEnum.USER}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, RoleSchema(many=True))
    def get(self):
        roles_instance = RoleModel.query.options(noload('*')).all()
        return roles_instance
    
    @check_permission(ResourceEnum.ROLE, f'{ServiceEnum.USER}-{PermissionEnum.CREATE}', request)
    @blp.arguments(RoleSchema)
    @blp.response(200, RoleSchema)
    def post(self, args):
        permissions_id_list = args.pop("permissions", None)
        role_instace = RoleModel(**args)
        if permissions_id_list:
            permissions_instance = PermissionModel.query.filter(PermissionModel.id.in_(permissions_id_list)).all()
            role_instace.permissions.extend(permissions_instance)
        db.session.add(role_instace)
        db.session.commit()
        return jsonify(role_instace.id)


@blp.route("/entity/role/<string:role_id>")
class RoleCollection(MethodView):
    @check_permission(ResourceEnum.ROLE, f'{ServiceEnum.USER}-{PermissionEnum.READ_ONE}', request)
    @blp.response(200, RoleSchema)
    def get(self, role_id):
        role_instance = RoleModel.query.get_or_404(role_id)
        return role_instance
    
    @check_permission(ResourceEnum.ROLE, f'{ServiceEnum.USER}-{PermissionEnum.UPDATE}', request)
    @blp.arguments(RoleSchema)
    @blp.response(200, RoleSchema)
    def put(self, body, role_id):
        try:
            role_instance = RoleModel.query.get_or_404(role_id)
            if role_instance:
                roles_permissions_to_unbound = RolesPermissions.query.filter(
                    RolesPermissions.role_id == role_instance.id).all()
                for role_permission in roles_permissions_to_unbound:
                    role_permission.delete()
                role_instance.displayName = body["displayName"]
                role_instance.name = body["name"]
                role_instance.limit = body.get("limit")
                role_instance.scope = body.get("scope")
                if "permissions" in body:
                    permissions_instance = PermissionModel.query.filter(
                        PermissionModel.id.in_(body["permissions"])).all()
                    role_instance.permissions.extend(permissions_instance)
            else:
                return {"message": "Role not updated."}
            db.session.commit()
            return role_instance
        except SQLAlchemyError:
            abort(500, message="An error occurred while inserting the item.")

    @check_permission(ResourceEnum.ROLE, f'{ServiceEnum.USER}-{PermissionEnum.DELETE}', request)
    def delete(self, role_id):
        role_instance = RoleModel.query.get_or_404(role_id)
        role_instance.delete()
        db.session.commit()
        return {"message": "Role deleted"}, 200


@blp.route("/entity/role/resource/all/<string:role_id>")
class RoleCollection(MethodView):
    @check_permission(ResourceEnum.ROLE, f'{ServiceEnum.USER}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200)
    def get(self, role_id):
        # retorna una lista de los recursos con los id de sus permisos, asociados a la id del rol
        try:
            permission_id_list = []
            role_instance = RoleModel.query.get_or_404(role_id)
            roles_permissions_instace = RolesPermissions.query.filter(
                RolesPermissions.role_id==role_instance.id).all()
            for item in roles_permissions_instace:
                    permission_id_list.append(item.permission_id)
            permissions_instances = PermissionModel.query.filter(
                PermissionModel.id.in_(permission_id_list)).all()

            resource_permissions_list = []
            resource_list = []
            for permission in permissions_instances:
                resource_list.append(permission.resources.name)
            unique_resource_list = set(resource_list)
            for resource in unique_resource_list:
                permisos_id = []
                for permission in permissions_instances:
                    if permission.resources.name == resource:
                        permisos_id.append(permission.id)
                resource_permissions_list.append({
                    "nombre_recurso": resource,
                    "permisos_id": permisos_id
                })
            return resource_permissions_list
        except SQLAlchemyError:
            abort(500, message="An error occurred while listing items.")


@blp.route("/entity/role/<string:role_id>/resource/<string:resource_id>")
class RoleCollection(MethodView):
    @check_permission(ResourceEnum.ROLE, f'{ServiceEnum.USER}-{PermissionEnum.UPDATE}', request)
    @blp.arguments(RoleDumpSchema)
    def put(self, body, role_id, resource_id):
        try:
            resource_instance = ResourceModel.query.get_or_404(resource_id)
            role_instance = RoleModel.query.get_or_404(role_id)
            resource_instance.name = body["nombre"]
            permissions_instances = PermissionModel.query.filter(
                    PermissionModel.resource_id==resource_id).all()
            for permission in permissions_instances:
                permission.resource_id = None
            permissions_instances = PermissionModel.query.filter(
                    PermissionModel.id.in_(body["permisos_id"])).all()
            for permission in permissions_instances:
                permission.resource_id = resource_id

            permissions_to_unbound = RolesPermissions.query.filter(
                RolesPermissions.role_id==role_instance.id).all()
            for role_permission in permissions_to_unbound:
                role_permission.delete()
            permissions_instance = PermissionModel.query.filter(
                PermissionModel.id.in_(body["permisos_id"])).all()
            role_instance.permissions.extend(permissions_instance)
            db.session.commit()
            return jsonify({"message": "Fields Updated"}), 200
        except SQLAlchemyError:
            abort(500, message="An error occurred while inserting the item.")

@blp.route("/entity/role/download-file")
class RoleReport(MethodView):
    @check_permission(ResourceEnum.ROLE, f'{ServiceEnum.USER}-{PermissionEnum.REPORT_DOWNLOAD}', request)
    def get(self):
        """ Downloads all Roles in XLSX format """
        role_data = RoleModel.query.all()
        roles = []
        for role in role_data:
            if role.permissions:
                for permission in role.permissions:
                    role_dict = {
                        "Nombre del perfil": role.displayName,
                        "Estado": role.active,
                        "Limite de Usuarios": "",
                        "Alcance": "",
                        "action": permission.action,
                        "Módulo": permission.resources.name,
                    }
                    roles.append(role_dict)
            else:
                role_dict = {
                    "Nombre del perfil": role.displayName,
                    "Estado": role.active,
                    "Limite de Usuarios": "",
                    "Alcance": "",
                    "action": "",
                    "Módulo": "",
                }
                roles.append(role_dict)

        df = pd.DataFrame(roles)

        df[['Servicio', 'Permiso']] = df['action'].str.split('-', expand=True)
        df.drop(columns=['action'], inplace=True)
        df = pd.get_dummies(df, columns=["Permiso"])
        df.rename(columns={
            'Permiso_create': 'Crear',
            'Permiso_delete': 'Eliminar',
            'Permiso_read_all': 'Visualizar Todo',
            'Permiso_read_one': 'Visualizar Uno',
            'Permiso_update': 'Editar'}, inplace=True)
        columns_to_group = ['Módulo', 'Servicio']
        df.sort_values(by=columns_to_group, inplace=True)
        df_compressed = df.groupby(columns_to_group).sum().reset_index()
        columns_to_keep = columns_to_group + ['Nombre del perfil', 'Estado']
        df_compressed = df_compressed.merge(df[columns_to_keep], on=columns_to_group)
        df = df_compressed
        df.drop(columns=['Nombre del perfil_x', 'Estado_x'], inplace=True)
        df.rename(columns={'Estado_y': 'Estado', 'Nombre del perfil_y': 'Nombre del perfil'}, inplace=True)
        df.drop_duplicates(inplace=True, keep='first')
        df.drop(columns=['Servicio'], inplace=True)
        df.replace({1: 'SI', 0: 'NO'}, inplace=True)
        df['Estado'].replace({True: 'ACTIVO', False: 'INACTIVO'}, inplace=True)
        new_order = [
            'Nombre del perfil', 'Estado', 'Limite de Usuarios', 'Alcance', 'Módulo',
            'Crear', 'Visualizar Uno', 'Visualizar Todo', 'Editar', 'Eliminar']
        df = df[new_order]
        excel_file = 'perfiles_data.xlsx'
        df.to_excel(excel_file, index=False)

        response = make_response(send_file(excel_file, as_attachment=True))
        response.headers['Content-Disposition'] = f'attachment; filename={excel_file}'
        response.headers['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'

        try:
            return response
        finally:
            os.remove(excel_file)


@blp.route("/entity/role/<string:role_id>/permission")
class RoleCollection(MethodView):

    @check_permission(ResourceEnum.ROLE, f'{ServiceEnum.USER}-{PermissionEnum.UPDATE}', request)
    @blp.arguments(RoleSchema)
    #@blp.response(200, RoleSchema)
    def put(self, body, role_id):
        try:
            role_instance = RoleModel.query.get_or_404(role_id)
            if role_instance:
                roles_permisos = RolesPermissions.query.filter(
                    RolesPermissions.role_id == role_instance.id).all()
                for item_permiso in roles_permisos:
                    db.session.delete(item_permiso)

                if "permissions" in body:
                    permissions_instance = PermissionModel.query.filter(
                        PermissionModel.id.in_(body["permissions"])).all()
                    role_instance.permissions.extend(permissions_instance)
            else:
                return {"message": "Permisos No actualizados"}, 304
            db.session.commit()
            role_validado = RoleSchema().dump(role_instance)
            return role_validado
        except Exception as e:
            abort(500, message="Error - al actualizar permisos")