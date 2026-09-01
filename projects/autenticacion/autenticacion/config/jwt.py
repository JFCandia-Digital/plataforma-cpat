from flask import jsonify
#from models import UserModel
# from config import BLOCKLIST


def jwtConfigs(jwt):
    """
    # here define callback function which returns current user model
    @jwt.user_lookup_loader
    def user_lookup_callback(_jwt_header, jwt_data):
        #  callback for fetching authenticated user from db
        identity = jwt_data["sub"]
        return UserModel.query.filter_by(id=identity).one_or_none()
    """
    # @jwt.token_in_blocklist_loader
    # def check_if_token_in_blocklist(jwt_header, jwt_payload):
    #     return jwt_payload["jti"] in BLOCKLIST

    @jwt.revoked_token_loader
    def revoked_token_callback(jwt_header, jwt_payload):
        return (
            jsonify(
                {"description": "The token has been revoked.",
                    "error": "token_revoked"}
            ),
            401,
        )

    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return (
            jsonify({"message": "The token has expired.",
                    "error": "token_expired"}),
            401,
        )

    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return (
            jsonify(
                {"message": "Signature verification failed.", "error": "invalid_token"}
            ),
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
    def missing_token_callback(error='Request does not contain an access token.'):
        return (
            jsonify(
                {
                    "description": error,
                    "error": "unauthorized",
                }
            ),
            401,
        )
    return
