import os
import datetime
from flask import redirect, request, jsonify
from flask.views import MethodView
from flask_smorest import Blueprint, abort
from flask_jwt_extended import create_access_token, create_refresh_token, get_jwt_identity, jwt_required
from cpat_api.modules.autenticacion.config import cache
from cpat_api.modules.autenticacion.repositorio.usuarios import UsuariosRepositorio
from claveunica import oauth2_claveunica

import logging
logging.basicConfig(format='%(asctime)s | %(levelname)s: %(message)s', level=logging.DEBUG)

blp = Blueprint("IdentityProvider", __name__, description="Identity Provider Operations")


@blp.route("/")
def get():
    message = "Hello World, Identity Providers"
    return message, 200


@blp.route("/oauth")
class UserOAuth(MethodView):
    def get(self):
        state = oauth2_claveunica.generate_state()
        logging.info(f"State: {state}")
        cache.set(state, {'remote_addr': request.remote_addr}, 1800)

        url = oauth2_claveunica.get_url_login_claveunica(os.getenv('CLAVE_UNICA_AUTH_ENDPOINT'),
                                                         os.getenv('CLAVE_UNICA_CLIENT_ID'),
                                                         os.getenv('CLAVE_UNICA_REDIRECT_URI'), state)
        
        logging.info(f"URL: {url}")
        return redirect(url)


@blp.route("/callback/claveunica")
class UserOAuthCallback(MethodView):
    def get(self):

        authorization_code = request.args.get('code')
        state = request.args.get('state')
        cache_data = cache.get(state)

        if cache_data is None:
            abort(400, message="Expired State. Please, try again.")

        access_token_json = oauth2_claveunica.request_authorization_code(
            os.getenv('CLAVE_UNICA_OPENID_TOKEN'),
            os.getenv('CLAVE_UNICA_CLIENT_ID'),
            os.getenv('CLAVE_UNICA_CLIENT_SECRET'),
            os.getenv('CLAVE_UNICA_REDIRECT_URI'),
            authorization_code,
            state
        )
        access_token = access_token_json.get('access_token')
        # obtain user info
        user_claveunica = oauth2_claveunica.request_info_user(
            os.getenv('CLAVE_UNICA_OPENID_USER_INFO'),
            access_token
        )
        info_run = user_claveunica['RolUnico']
        try:
            user = UsuariosRepositorio.verificar_usuario(info_run['numero'])
            if user is None:
                return redirect(f"{os.getenv('BASE_URL')}auth/error")
            """
            else:
                user.touch()
            """
            rut = user["rut"]
            access_token = create_access_token(identity=str(rut), fresh=True)
            refresh_token = create_refresh_token(identity=str(rut))

            logging.info(f"USER: {user}")
            logging.info(f"TOKEN: {access_token}")
            logging.info(f"REFRESH: {refresh_token}")
            landing = f"{os.getenv('BASE_URL', '').rstrip('/')}/callback/claveunica"
            logging.info(f"URL: {landing}?token={access_token}&refresh_token={refresh_token}&rut={rut}")
            return redirect(f"{landing}?token={access_token}&rut={rut}")

        except Exception as e:
            logging.error(e)
            abort(500, message="A problem ocurred.")

@blp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    # La librería buscará automáticamente el refresh_token en el JSON enviado (en la clave 'refresh_token' por defecto)
    current_user_id = get_jwt_identity()
    new_access_token = create_access_token(identity=current_user_id, fresh=False)
    return jsonify({"access_token": new_access_token}), 200
