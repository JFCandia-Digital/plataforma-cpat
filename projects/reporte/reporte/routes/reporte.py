import logging
from flask import jsonify
from flask.views import MethodView
from flask_smorest import Blueprint, abort

blp = Blueprint("Reporte", __name__, description="Reporte")

@blp.route("/")
class Reporte(MethodView):
    def get(self):
        try:
            return jsonify('Servicio de Reporte!'), 200            
        except Exception as e:
            logging.error(e)
            return jsonify({"error": str(e)}), 500
