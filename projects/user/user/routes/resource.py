from flask import request, jsonify
from flask.views import MethodView
from sqlalchemy.exc import SQLAlchemyError
from check_permission import check_permission
from flask_smorest import Blueprint, abort
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum
from config.db import db
from models import ResourceModel
from dto import ResourceSchema


blp = Blueprint("Resource", __name__, description="Resource")

@blp.route("/entity/resource")
class ResourceCollection(MethodView):
    @check_permission(ResourceEnum.RESOURCE, f'{ServiceEnum.USER}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, ResourceSchema(many=True))
    def get(self):
        resource_instance = ResourceModel.query.all()
        return resource_instance
    
    @check_permission(ResourceEnum.RESOURCE, f'{ServiceEnum.USER}-{PermissionEnum.CREATE}', request)
    @blp.arguments(ResourceSchema)
    @blp.response(200, ResourceSchema)
    def post(self, args):
        resource_instace = ResourceModel(**args)
        db.session.add(resource_instace)
        db.session.commit()
        return jsonify(resource_instace.id)


@blp.route("/entity/resource/<string:resource_id>")
class ResourceCollection(MethodView):
    @check_permission(ResourceEnum.RESOURCE, f'{ServiceEnum.USER}-{PermissionEnum.READ_ONE}', request)
    @blp.response(200, ResourceSchema)
    def get(self, resource_id):
        resource_instance = ResourceModel.query.get_or_404(resource_id)
        return resource_instance

    @check_permission(ResourceEnum.RESOURCE, f'{ServiceEnum.USER}-{PermissionEnum.DELETE}', request)
    def delete(self, resource_id):
        resource_instance = ResourceModel.query.get_or_404(resource_id)
        resource_instance.delete()
        db.session.commit()
        return {"message": "Resource deleted"}, 200
