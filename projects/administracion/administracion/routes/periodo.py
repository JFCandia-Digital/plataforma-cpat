import os
import datetime
from flask import request
from flask_smorest import Blueprint, abort



import logging
logging.basicConfig(format='%(asctime)s | %(levelname)s: %(message)s', level=logging.DEBUG)

blp = Blueprint("Periodo", __name__, description="Operaciones de reporte")


@blp.route("/periodos")
def get():
    message = "Hello World, Periodos"
    return message, 200

@blp.route("/estado-periodo")
def estado_periodo():
    message = "Hello World, estado Periodos"
    return message, 200