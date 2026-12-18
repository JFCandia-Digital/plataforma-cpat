import os
import datetime
import secrets
import time
from urllib.parse import urlparse
from flask import current_app, redirect, request, jsonify
from flask.views import MethodView
from flask_smorest import Blueprint
from flask_jwt_extended import create_access_token, create_refresh_token, get_jwt, get_jwt_identity, jwt_required
from backend.modules.autenticacion.config import cache
from backend.modules.autenticacion.repositorio.usuarios import UsuariosRepositorio
from backend.shared.claveunica import oauth2_claveunica
import logging

logger = logging.getLogger(__name__)
blp = Blueprint("autenticacion", __name__, description="endpoints de autenticacion")

# Cookie que ata el state al navegador que inició el login (protección CSRF del flujo OAuth)
STATE_COOKIE = "oauth_state"
STATE_COOKIE_PATH = "/auth/callback"
STATE_TTL = 600
# Cookie que ata el code de un solo uso al navegador que completó el callback (protección Login CSRF - F25)
EXCHANGE_COOKIE = "oauth_exchange"
EXCHANGE_COOKIE_PATH = "/"  # Cambia a "/" si el front llama vía prefijo de proxy (ej. /api/auth/exchange)
EXCHANGE_TTL = 60
# Segundos en que un refresh_token ya usado se acepta de nuevo sin considerarlo robado (renovaciones simultáneas del front)
REFRESH_GRACIA = 30


@blp.route("/oauth")
class UserOAuth(MethodView):
    def get(self):
        state = oauth2_claveunica.generate_state()
        # Con prefijo: el callback borra la clave que llega en state, y no debe poder alcanzar otras (sesion_revocada:, etc.)
        cache.set(f"oauth_state:{state}", True, STATE_TTL)

        # La cookie se crea en el host de esta request; si ClaveÚnica vuelve a otro host, no viaja al callback
        redirect_uri = os.getenv("CLAVE_UNICA_REDIRECT_URI", "")
        if urlparse(redirect_uri).netloc != request.host:
            logger.warning(
                f"/oauth abierto en {request.host} pero ClaveÚnica vuelve a {urlparse(redirect_uri).netloc}: "
                f"la cookie {STATE_COOKIE} no viajará y el callback rechazará el state"
            )

        url = oauth2_claveunica.get_url_login_claveunica(
            os.getenv("CLAVE_UNICA_AUTH_ENDPOINT"), os.getenv("CLAVE_UNICA_CLIENT_ID"), redirect_uri, state
        )
        resp = redirect(url)
        resp.set_cookie(
            STATE_COOKIE,
            state,
            max_age=STATE_TTL,
            httponly=True,
            samesite="Lax",
            secure=os.getenv("CLAVE_UNICA_REDIRECT_URI", "").startswith("https"),
            path=STATE_COOKIE_PATH,
        )
        return resp


@blp.route("/auth/callback")
class UserOAuthCallback(MethodView):
    def get(self):
        authorization_code = request.args.get("code")
        state = request.args.get("state")

        # El state debe venir del mismo navegador (cookie) y ser de un solo uso (se borra de Redis)
        cookie = request.cookies.get(STATE_COOKIE)
        if not state or state != cookie or not cache.delete(f"oauth_state:{state}"):
            if not state:
                motivo = "ClaveÚnica no devolvió state"
            elif cookie is None:
                motivo = f"no llegó la cookie {STATE_COOKIE} (host del callback: {request.host})"
            elif state != cookie:
                motivo = "la cookie no coincide con el state"
            else:
                motivo = "state vencido, ya usado o Redis no lo tiene"
            logger.warning(f"Callback ClaveÚnica rechazado: {motivo}")
            # Pantalla amigable del SPA en vez del 400 en JSON; desde ahí el usuario vuelve a iniciar sesión
            resp = redirect(f"{os.getenv('BASE_URL')}auth/error?motivo=state_expirado")
            resp.delete_cookie(STATE_COOKIE, path=STATE_COOKIE_PATH)
            return resp

        # Cualquier falla con ClaveÚnica (cancelación, status != 200, timeout, respuesta sin RolUnico)
        # termina en la pantalla de error del SPA en vez de un 500 en JSON
        target = f"{os.getenv('BASE_URL')}auth/error"
        exchange_nonce = None
        try:
            access_token_json = oauth2_claveunica.request_authorization_code(
                os.getenv("CLAVE_UNICA_OPENID_TOKEN"),
                os.getenv("CLAVE_UNICA_CLIENT_ID"),
                os.getenv("CLAVE_UNICA_CLIENT_SECRET"),
                os.getenv("CLAVE_UNICA_REDIRECT_URI"),
                authorization_code,
                state,
            )
            access_token = access_token_json.get("access_token")
            # obtain user info
            user_claveunica = oauth2_claveunica.request_info_user(
                os.getenv("CLAVE_UNICA_OPENID_USER_INFO"), access_token
            )
            user = UsuariosRepositorio.verificar_usuario(user_claveunica["RolUnico"]["numero"])
            if user is not None:
                # Los tokens no viajan en la URL: el SPA canjea este código de un solo uso en POST /auth/exchange
                # atado a una cookie HttpOnly de este mismo navegador (F25 / CWE-352)
                code = secrets.token_urlsafe(32)
                exchange_nonce = secrets.token_urlsafe(32)
                cache.set(
                    f"auth_code:{code}",
                    {"rut": str(user["rut"]), "nonce": exchange_nonce},
                    EXCHANGE_TTL,
                )
                target = f"{os.getenv('BASE_URL')}auth/waiting?code={code}"
        except Exception as e:
            logging.error(f"Callback ClaveÚnica falló: {e!r}")

        resp = redirect(target)
        resp.delete_cookie(STATE_COOKIE, path=STATE_COOKIE_PATH)
        if exchange_nonce is not None:
            resp.set_cookie(
                EXCHANGE_COOKIE,
                exchange_nonce,
                max_age=EXCHANGE_TTL,
                httponly=True,
                samesite="Lax",
                secure=os.getenv("CLAVE_UNICA_REDIRECT_URI", "").startswith("https"),
                path=EXCHANGE_COOKIE_PATH,
            )
        return resp


@blp.route("/auth/exchange", methods=["POST"])
def exchange():
    code = (request.get_json(silent=True) or {}).get("code")
    exchange_nonce = request.cookies.get(EXCHANGE_COOKIE)
    key = f"auth_code:{code}"
    payload = cache.get(key) if code else None

    # delete solo es True para quien efectivamente borró la clave: el código sirve una sola vez
    if payload is None or not cache.delete(key):
        resp = jsonify(message="Código inválido o expirado.", error="invalid_code")
        resp.delete_cookie(EXCHANGE_COOKIE, path=EXCHANGE_COOKIE_PATH)
        return resp, 400

    rut = payload.get("rut") if isinstance(payload, dict) else None
    expected_nonce = payload.get("nonce") if isinstance(payload, dict) else None

    if (
        not rut
        or not expected_nonce
        or not exchange_nonce
        or not secrets.compare_digest(str(expected_nonce), str(exchange_nonce))
    ):
        logger.warning("Exchange rechazado: cookie oauth_exchange ausente o no coincide con el código")
        resp = jsonify(message="Código inválido o expirado.", error="invalid_code")
        resp.delete_cookie(EXCHANGE_COOKIE, path=EXCHANGE_COOKIE_PATH)
        return resp, 400

    # sid identifica la sesión: logout o reuso de un refresh la revocan entera (ver token_in_blocklist_loader en app.py)
    sid = {"sid": secrets.token_urlsafe(16)}
    resp = jsonify(
        access_token=create_access_token(identity=rut, fresh=True, additional_claims=sid),
        refresh_token=create_refresh_token(identity=rut, additional_claims=sid),
        rut=rut,
    )
    resp.delete_cookie(EXCHANGE_COOKIE, path=EXCHANGE_COOKIE_PATH)
    return resp, 200


def _sid(token):
    # Tokens emitidos antes de que existiera sid: su propio jti hace de sesión
    return token.get("sid") or token["jti"]


def _ttl_revocacion(restante_refresh: int) -> int:
    """Garantiza que la marca de revocación viva al menos tanto como un access_token completo."""
    access_expires = current_app.config.get("JWT_ACCESS_TOKEN_EXPIRES", datetime.timedelta(minutes=20))
    access_ttl = (
        int(access_expires.total_seconds()) if isinstance(access_expires, datetime.timedelta) else int(access_expires)
    )
    return max(restante_refresh, access_ttl, 1)


@blp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    current_user_id = get_jwt_identity()
    token = get_jwt()
    segundos_restantes = max(token["exp"] - time.time(), 1)
    restante = int(segundos_restantes)

    if not cache.add(f"refresh_usado:{token['jti']}", int(time.time()), restante):
        usado = cache.get(f"refresh_usado:{token['jti']}") or 0
        if time.time() - usado > REFRESH_GRACIA:
            cache.set(f"sesion_revocada:{_sid(token)}", True, _ttl_revocacion(restante))
            logger.warning(f"Reuso de refresh_token: sesión revocada (rut {current_user_id})")
            return jsonify(message="La sesión fue revocada.", error="token_reused"), 401

    if UsuariosRepositorio.verificar_usuario(current_user_id) is None:
        return jsonify(message="Usuario inactivo o inexistente.", error="user_inactive"), 401

    sid = {"sid": _sid(token)}
    access_expires = current_app.config.get("JWT_ACCESS_TOKEN_EXPIRES", datetime.timedelta(minutes=20))
    delta_restante = datetime.timedelta(seconds=segundos_restantes)
    access_delta = (
        min(access_expires, delta_restante) if isinstance(access_expires, datetime.timedelta) else delta_restante
    )

    return jsonify(
        access_token=create_access_token(
            identity=current_user_id,
            fresh=False,
            additional_claims=sid,
            expires_delta=access_delta,
        ),
        refresh_token=create_refresh_token(
            identity=current_user_id,
            additional_claims=sid,
            expires_delta=delta_restante,
        ),
    ), 200


@blp.route("/logout", methods=["POST"])
@jwt_required(refresh=True)
def logout():
    token = get_jwt()
    restante = max(int(token["exp"] - time.time()), 1)
    cache.set(f"sesion_revocada:{_sid(token)}", True, _ttl_revocacion(restante))
    return jsonify(message="Sesión cerrada."), 200
