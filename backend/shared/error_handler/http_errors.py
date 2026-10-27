"""Mapeo de HTTPException a su status, compartido por los errorhandler(Exception) de los módulos.

Los errores de token no pasan por aquí: se responden antes, en
``backend.shared.jwt_connector.connector.verificar_token_en_before_request``.
"""

from __future__ import annotations


def http_for_uncaught(exc: BaseException):
    """abort(404), 405 o el Forbidden de check_permission no deben salir como 500 del handler genérico."""
    from werkzeug.exceptions import HTTPException

    if isinstance(exc, HTTPException):
        return {"message": exc.description or str(exc)}, int(exc.code or 500)
    return None
