import logging

from flask import jsonify
import jwt as pyjwt

logger = logging.getLogger(__name__)


def jwtConfigs(jwt):
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return (
            jsonify({"message": "The token has expired.", "error": "token_expired"}),
            401,
        )

    @jwt.revoked_token_loader
    def revoked_token_callback(jwt_header, jwt_payload):
        return (
            jsonify({"message": "The token has been revoked.", "error": "token_revoked"}),
            401,
        )

    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        # El motivo real (firma, formato, refresh usado como access, etc.) va al log, no al cliente
        logger.info(f"Token inválido: {error}")
        return (
            jsonify({"message": "Token inválido.", "error": "invalid_token"}),
            401,
        )

    @jwt.needs_fresh_token_loader
    def token_not_fresh_callback(jwt_header, jwt_payload):
        return (
            jsonify(
                {
                    "description": "The token is not fresh.",
                    "error": "fresh_token_required",
                }
            ),
            401,
        )

    @jwt.unauthorized_loader
    def missing_token_callback(error="Request does not contain an access token."):
        return (
            jsonify(
                {
                    "description": error,
                    "error": "unauthorized",
                }
            ),
            401,
        )


def verificar_token_en_before_request():
    """
    Corre en before_request (antes que webargs) para que todo error de token sea 401 y no el 500
    del errorhandler(Exception) de cada módulo.
    """
    from flask_jwt_extended import verify_jwt_in_request
    from flask_jwt_extended.exceptions import JWTExtendedException

    try:
        # Forzamos la verificación al principio del before_request
        verify_jwt_in_request()
        return None  # Si el token está vigente (menos de 2 horas), no hace nada.

    except pyjwt.exceptions.ExpiredSignatureError:
        # Si el token expiró, evitamos el crash 500 y devolvemos tu 401 limpio
        return jsonify({"message": "The token has expired.", "error": "token_expired"}), 401

    except pyjwt.exceptions.InvalidTokenError as e:
        # Token mal formado o con firma inválida (p. ej. "Not enough segments"): 401, no 500
        logger.info(f"Token inválido: {e}")
        return jsonify({"message": "Token inválido.", "error": "invalid_token"}), 401

    except JWTExtendedException as e:
        # Sin token, refresh usado como access, token revocado
        return jsonify({"message": str(e)}), 401
