import logging
from config.db import db
from flask import jsonify, request
from flask.views import MethodView
from flask_smorest import Blueprint
from check_permission import check_permission
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum
from dto import OtfSchema
from models import OtfModel

blp = Blueprint("Otf", __name__, description="Otf")


@blp.route("/entity/otf/law/<string:law_id>")
class OtfCollection(MethodView):
    #@check_permission(ResourceEnum.PLAN, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, OtfSchema(many=True))
    def get(self, law_id):
        try:
            otfs = OtfModel.query.filter_by(law_id=law_id).all()
            print (otfs)
            if not otfs:
                return jsonify([]), 200
            return jsonify([n.to_dict() for n in otfs]), 200
        except Exception as e:
            logging.error(f"Error: {e}")
            return jsonify({"error": "Internal Server Error"}), 500



@blp.route("/entity/otf/<string:otf_id>")
class OtfCollection(MethodView):
    #@check_permission(ResourceEnum.NOTIFICATIONS, f'{ServiceEnum.USER}-{PermissionEnum.UPDATE}', request)
    @blp.response(200, OtfSchema)
    def put(self, otf_id):
        try:
            body = request.get_json()
            body['updated_by'] = request.headers["X-User-Id"]
            otf = OtfModel.query.get_or_404(otf_id)
            for column in OtfModel.__table__.columns:
                field = column.name
                if field in body:
                    setattr(otf, field, body[field])
            db.session.commit()
            return jsonify({"message": "Otf actualizada exitosamente."}), 200
        except Exception as e:
            logging.error(f"Error: {e}")
            return jsonify({"error": "Internal Server Error"}), 500




