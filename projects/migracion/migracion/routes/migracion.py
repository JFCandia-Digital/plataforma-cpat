import logging
from flask.views import MethodView
from flask_smorest import Blueprint
from flask import request, jsonify

blp = Blueprint("Migracion", __name__, description="Migracion")

@blp.route("/")
class Migracion(MethodView):
    def get(self):
        try:
            return jsonify('Servicio de Migración!'), 200            
        except Exception as e:
            logging.error(e)
            return jsonify({"error": str(e)}), 500