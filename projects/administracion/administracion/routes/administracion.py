import os
import datetime
from flask import redirect, request
from flask_smorest import Blueprint, abort
from flask_jwt_extended import create_access_token, create_refresh_token


import logging
logging.basicConfig(format='%(asctime)s | %(levelname)s: %(message)s', level=logging.DEBUG)

blp = Blueprint("Administracion", __name__, description="Operaciones de administracion")


@blp.route("/")
def get():
    message = "Hello World, Identity Providers"
    return message, 200

