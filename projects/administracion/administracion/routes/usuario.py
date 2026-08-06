import os
import datetime
from flask import redirect, request
from flask.views import MethodView
from flask_smorest import Blueprint, abort
from service.usuarios_services import UsuariosService
from flask import jsonify, make_response
import logging

logging.basicConfig(format='%(asctime)s | %(levelname)s: %(message)s', level=logging.DEBUG)

blp = Blueprint("Usuario", __name__, description="Operaciones de usuarios")


def convertir_datos_a_listas(obj):
    """
    converitir conjuntos a listas in a dictionary or a list.
    """
    if isinstance(obj, set):
        return list(obj)
    elif isinstance(obj, dict):
        return {key: convertir_datos_a_listas(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convertir_datos_a_listas(element) for element in obj]
    else:
        return obj

def construir_response(response: dict, status_code: int):
    response = convertir_datos_a_listas(response)
    return make_response(jsonify(response), status_code)

@blp.route("/usuarios/<int:usuario_id>", methods=["GET"])
class Usuario(MethodView):
    def get(self, usuario_id=None):
        headers = request.headers
        params = request.args
        usuario_service = UsuariosService()
        data, estado = usuario_service.obtener_usuarios_permisos(usuario_id, params)

        if data is None:
            abort(404)
        return construir_response(data, 200), 200