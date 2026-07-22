from werkzeug.local import LocalProxy
from flask import current_app

_crud = LocalProxy(lambda: current_app.extensions["crud"])
