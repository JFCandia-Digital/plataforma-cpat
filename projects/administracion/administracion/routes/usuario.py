import os
import datetime
from flask import redirect, request
from flask.views import MethodView
from flask_smorest import Blueprint, abort
from service.usuarios_services import UsuariosService
from .routes_utils import *
import logging

logging.basicConfig(format='%(asctime)s | %(levelname)s: %(message)s', level=logging.DEBUG)

blp = Blueprint("Usuario", __name__, description="Operaciones de usuarios")


@blp.route("/usuarios/<int:usuario_id>", methods=["GET"])
class Usuario(MethodView):
    def get(self, usuario_id=None):

        params = request.args
        usuario_service = UsuariosService()
        data, estado = usuario_service.obtener_usuarios_permisos(usuario_id, params)

        if data is None:
            abort(404)
        return construir_response(data, 200)