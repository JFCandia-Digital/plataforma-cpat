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

blp = Blueprint("Contenido", __name__, description="Contenido")

@blp.route("/")
class Contenido(MethodView):
    def get(self):
        try:
            return jsonify('Servicio de Contenido!'), 200            
        except Exception as e:
            logging.error(e)
            return jsonify({"error": str(e)}), 500