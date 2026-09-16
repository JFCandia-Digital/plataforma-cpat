"""Mapeo de excepciones JWT/HTTP a status, compartido por los módulos de negocio.

No es autenticación. El login vive en ``backend.modules.autenticacion``.
"""

from __future__ import annotations


def http_for_uncaught(exc: BaseException):
    """JWT / PermissionError / HTTPException no deben salir como 500 del handler genérico."""
    from werkzeug.exceptions import HTTPException

    if isinstance(exc, HTTPException):
        return {"message": exc.description or str(exc)}, int(exc.code or 500)
    msg = str(exc)
    lowered = msg.lower()
    name = type(exc).__name__
    jwt_names = {
        "NoAuthorizationError",
        "InvalidHeaderError",
        "JWTDecodeError",
        "WrongTokenError",
        "RevokedTokenError",
        "FreshTokenRequired",
        "CSRFError",
        "UserLookupError",
    }
    if (
        isinstance(exc, PermissionError)
        or name in jwt_names
        or "unauthorized" in lowered
        or "falta header" in lowered
        or "missing authorization header" in lowered
        or "token has expired" in lowered
        or "signature verification failed" in lowered
    ):
        return {"message": msg}, 401
    return None
