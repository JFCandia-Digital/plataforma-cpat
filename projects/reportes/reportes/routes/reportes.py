import base64
from config.db import db
import logging, os, json
from flask.views import MethodView
from flask_smorest import Blueprint
from collections import defaultdict
from sqlalchemy import text, create_engine
from flask import jsonify, send_file, request
from check_permission import check_permission
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum

blp = Blueprint("Reportes", __name__, description="Reportes")

@blp.route("/entity/cpat1")
class Reportes(MethodView):
    def get(self):
        try:
            query = text("SELECT DISTINCT (institucion) FROM cpat.certificados WHERE institucion IS NOT NULL")
            raw_result = db.session.execute(query).fetchall()
            result = [row[0] for row in raw_result]
            return jsonify(result), 200
        except Exception as e:
            logging.error(e)
            return jsonify({"error": str(e)}), 500