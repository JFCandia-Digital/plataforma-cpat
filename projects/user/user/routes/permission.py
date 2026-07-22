from flask import request, jsonify
from flask.views import MethodView
from sqlalchemy.exc import SQLAlchemyError
from check_permission import check_permission
from flask_smorest import Blueprint, abort
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum
from config.db import db
from models import PermissionModel
from dto import PermissionSchema


blp = Blueprint("Permission", __name__, description="Permission")

@blp.route("/entity/permission")
class PermissionCollection(MethodView):
    @check_permission(ResourceEnum.PERMISSION, f'{ServiceEnum.USER}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, PermissionSchema(many=True))
    def get(self):
        permissions_instance = PermissionModel.query.all()
        return permissions_instance
    
    @check_permission(ResourceEnum.PERMISSION, f'{ServiceEnum.USER}-{PermissionEnum.CREATE}', request)
    @blp.arguments(PermissionSchema)
    @blp.response(200, PermissionSchema)
    def post(self, args):
        resource_instace = PermissionModel(**args)
        db.session.add(resource_instace)
        db.session.commit()
        return jsonify(resource_instace.id)


@blp.route("/entity/permission/<string:permission_id>")
class PermissionCollection(MethodView):
    @check_permission(ResourceEnum.PERMISSION, f'{ServiceEnum.USER}-{PermissionEnum.READ_ONE}', request)
    @blp.response(200, PermissionSchema)
    def get(self, permission_id):
        permission_instance = PermissionModel.query.get_or_404(permission_id)
        return permission_instance
    
    @check_permission(ResourceEnum.PERMISSION, f'{ServiceEnum.USER}-{PermissionEnum.DELETE}', request)
    def delete(self, permission_id):
        permission_instance = PermissionModel.query.get_or_404(permission_id)
        permission_instance.delete()
        db.session.commit()
        return {"message": "Permission deleted"}, 200


@blp.route("/entity/permission/resource/<string:resource_id>")
class PermissionCollection(MethodView):
    @check_permission(ResourceEnum.PERMISSION, f'{ServiceEnum.USER}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, PermissionSchema(many=True))
    def get(self, resource_id):
        try:
            permissions = PermissionModel.query.filter(
                PermissionModel.resource_id==resource_id).all()
            return permissions
        except SQLAlchemyError:
            abort(500, message="An error occurred while getting permissions.")
