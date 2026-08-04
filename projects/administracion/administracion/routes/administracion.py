import os
import datetime
from flask import redirect, request
from flask.views import MethodView
from flask_smorest import Blueprint, abort
from flask_jwt_extended import create_access_token, create_refresh_token

from repositorio.usuarios import UsuariosRepositorio
from claveunica import oauth2_claveunica

import logging
logging.basicConfig(format='%(asctime)s | %(levelname)s: %(message)s', level=logging.DEBUG)

blp = Blueprint("IdentityProvider", __name__,
                description="Identity Provider Operations")


@blp.route("/")
def get():
    message = "Hello World, Identity Providers"
    return message, 200

