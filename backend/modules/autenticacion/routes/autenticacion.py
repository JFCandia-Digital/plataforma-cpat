import os
import datetime
import secrets
import time
from flask import redirect, request, jsonify
from flask.views import MethodView
from flask_smorest import Blueprint, abort
from flask_jwt_extended import create_access_token, create_refresh_token, get_jwt, get_jwt_identity, jwt_required
from backend.modules.autenticacion.config import cache
from backend.modules.autenticacion.repositorio.usuarios import UsuariosRepositorio
from backend.shared.claveunica import oauth2_claveunica
import logging

logger = logging.getLogger(__name__)
blp = Blueprint("autenticacion", __name__, description="endpoints de autenticacion")

# Cookie que ata el state al navegador que inició el login (protección CSRF del flujo OAuth)
STATE_COOKIE = "oauth_state"
STATE_COOKIE_PATH = "/callback/claveunica"
STATE_TTL = 600
# Segundos en que un refresh_token ya usado se acepta de nuevo sin considerarlo robado (renovaciones simultáneas del front)
REFRESH_GRACIA = 30


@blp.route("/oauth")
class UserOAuth(MethodView):
    def get(self):
        state = oauth2_claveunica.generate_state()
        cache.set(state, True, STATE_TTL)

        url = oauth2_claveunica.get_url_login_claveunica(os.getenv('CLAVE_UNICA_AUTH_ENDPOINT'),
                                                         os.getenv('CLAVE_UNICA_CLIENT_ID'),
                                                         os.getenv('CLAVE_UNICA_REDIRECT_URI'), state)
        resp = redirect(url)
        resp.set_cookie(STATE_COOKIE, state, max_age=STATE_TTL, httponly=True, samesite="Lax",
                        secure=os.getenv("CLAVE_UNICA_REDIRECT_URI", "").startswith("https"), path=STATE_COOKIE_PATH)
        return resp


@blp.route("/callback/claveunica")
class UserOAuthCallback(MethodView):
    def get(self):
        authorization_code = request.args.get('code')
        state = request.args.get('state')

        # El state debe venir del mismo navegador (cookie) y ser de un solo uso (se borra de Redis)
        if not state or state != request.cookies.get(STATE_COOKIE) or not cache.delete(state):
            abort(400, message="Expired State. Please, try again.")

        # Cualquier falla con ClaveÚnica (cancelación, status != 200, timeout, respuesta sin RolUnico)
        # termina en la pantalla de error del SPA en vez de un 500 en JSON
        target = f"{os.getenv('BASE_URL')}auth/error"
        try:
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
            user = UsuariosRepositorio.verificar_usuario(user_claveunica['RolUnico']['numero'])
            if user is not None:
                # Los tokens no viajan en la URL: el SPA canjea este código de un solo uso en POST /auth/exchange
                code = secrets.token_urlsafe(32)
                cache.set(f"auth_code:{code}", str(user["rut"]), 60)
                target = f"{os.getenv('BASE_URL')}auth/callback?code={code}"

        except Exception as e:
            logging.error(f"Callback ClaveÚnica falló: {e!r}")

        resp = redirect(target)
        resp.delete_cookie(STATE_COOKIE, path=STATE_COOKIE_PATH)
        return resp

@blp.route("/auth/exchange", methods=["POST"])
def exchange():
    code = (request.get_json(silent=True) or {}).get("code")
    key = f"auth_code:{code}"
    rut = cache.get(key) if code else None
    # delete solo es True para quien efectivamente borró la clave: el código sirve una sola vez
    if rut is None or not cache.delete(key):
        return jsonify(message="Código inválido o expirado.", error="invalid_code"), 400
    # sid identifica la sesión: logout o reuso de un refresh la revocan entera (ver token_in_blocklist_loader en app.py)
    sid = {"sid": secrets.token_urlsafe(16)}
    return jsonify(
        access_token=create_access_token(identity=rut, fresh=True, additional_claims=sid),
        refresh_token=create_refresh_token(identity=rut, additional_claims=sid),
        rut=rut,
    ), 200


def _sid(token):
    # Tokens emitidos antes de que existiera sid: su propio jti hace de sesión
    return token.get("sid") or token["jti"]


@blp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    # El refresh_token llega en el header Authorization: Bearer <refresh_token> (JWT_TOKEN_LOCATION por defecto = headers)
    current_user_id = get_jwt_identity()
    token = get_jwt()
    restante = max(int(token["exp"] - time.time()), 1)

    # Rotación: cada refresh_token sirve una vez. Si vuelve a llegar pasada la gracia (dos pestañas o el timer y el
    # interceptor renovando a la vez), alguien más lo tiene: se revoca la sesión completa y ambos deben volver a entrar.
    if not cache.add(f"refresh_usado:{token['jti']}", int(time.time()), restante):
        usado = cache.get(f"refresh_usado:{token['jti']}") or 0
        if time.time() - usado > REFRESH_GRACIA:
            cache.set(f"sesion_revocada:{_sid(token)}", True, restante)
            logger.warning(f"Reuso de refresh_token: sesión revocada (rut {current_user_id})")
            return jsonify(message="La sesión fue revocada.", error="token_reused"), 401

    # Un usuario desactivado (o eliminado) no puede seguir renovando su sesión
    if UsuariosRepositorio.verificar_usuario(current_user_id) is None:
        return jsonify(message="Usuario inactivo o inexistente.", error="user_inactive"), 401

    # El nuevo refresh vence cuando vencía el original: la sesión dura como máximo JWT_REFRESH_TOKEN_EXPIRES desde el login
    sid = {"sid": _sid(token)}
    return jsonify(
        access_token=create_access_token(identity=current_user_id, fresh=False, additional_claims=sid),
        refresh_token=create_refresh_token(identity=current_user_id, additional_claims=sid,
                                           expires_delta=datetime.timedelta(seconds=restante)),
    ), 200


@blp.route("/logout", methods=["POST"])
@jwt_required(refresh=True)
def logout():
    # Revoca la sesión del refresh_token (Authorization: Bearer <refresh_token>): sus access y refresh dejan de servir
    token = get_jwt()
    cache.set(f"sesion_revocada:{_sid(token)}", True, max(int(token["exp"] - time.time()), 1))
    return jsonify(message="Sesión cerrada."), 200
