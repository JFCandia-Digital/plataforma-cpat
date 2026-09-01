import os
import datetime
from flask import redirect, request
from flask.views import MethodView
from flask_smorest import Blueprint, abort
from flask_jwt_extended import create_access_token, create_refresh_token

#from db_connector.connector import Cache
from config import cache
from repositorio.usuarios import UsuariosRepositorio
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
            #user = UserModel.query.filter(UserModel.rut_numero == info_run['numero']).first()
            if user is None:
                return redirect(f"{os.getenv('BASE_URL')}auth/error")
            """
            else:
                user.touch()
            """
            rut = user["rut"]
            access_token = create_access_token(
                identity=rut,
                fresh=True,
                expires_delta=datetime.timedelta(hours=10)
            )

            logging.info(f"USER: {user}")
            logging.info(f"URL: {os.getenv('BASE_URL')}auth/callback?token={access_token}&rut={rut}")
            return redirect(f"{os.getenv('BASE_URL')}auth/callback?token={access_token}&rut={rut}")

        except Exception as e:
            logging.error(e)
            abort(500, message="A problem ocurred.")
