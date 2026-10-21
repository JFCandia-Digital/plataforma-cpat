from flask import jsonify
import jwt as pyjwt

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
        # error trae el motivo real (firma, formato, refresh usado como access, etc.)
        return (
            jsonify({"message": error, "error": "invalid_token"}),
            401,
        )

    @jwt.needs_fresh_token_loader
    def token_not_fresh_callback(jwt_header, jwt_payload):
        return (
            jsonify({
                "description": "The token is not fresh.",
                "error": "fresh_token_required",
            }),
            401,
        )

    @jwt.unauthorized_loader
    def missing_token_callback(error='Request does not contain an access token.'):
        return (
            jsonify({
                "description": error,
                "error": "unauthorized",
            }),
            401,
        )


def verificar_token_en_before_request():
    """
    Solo atajamos la expiración, que es el único error que se mete
    en el camino de webargs y provoca el error 500.
    """
    from flask_jwt_extended import verify_jwt_in_request

    try:
        # Forzamos la verificación al principio del before_request
        verify_jwt_in_request()
        return None  # Si el token está vigente (menos de 2 horas), no hace nada.

    except pyjwt.exceptions.ExpiredSignatureError:
        # Si el token expiró, evitamos el crash 500 y devolvemos tu 401 limpio
        return jsonify({"message": "The token has expired.", "error": "token_expired"}), 401

    except pyjwt.exceptions.InvalidTokenError as e:
        # Token mal formado o con firma inválida (p. ej. "Not enough segments"): 401, no 500
        return jsonify({"message": str(e), "error": "invalid_token"}), 401