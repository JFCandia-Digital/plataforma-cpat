"""Auth del monolito — contratos de cpat-ms-auth-service (deprecado)."""

from __future__ import annotations

import logging
import os

import psycopg2
import psycopg2.extras
import requests
from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, decode_token

logger = logging.getLogger(__name__)

bp = Blueprint("cpat_auth", __name__)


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

_BASE_PERMISSIONS = [
    {"path": "/estado-periodo", "permissions": ["r"]},
    {"path": "/contenidos/ayuda", "permissions": ["r"]},
]


def _env(*names: str, default: str = "") -> str:
    for name in names:
        value = os.getenv(name)
        if value:
            return value
    return default


def _db_conn():
    return psycopg2.connect(
        host=_env("DB_HOST", default="localhost"),
        port=int(_env("DB_PORT", default="5432") or "5432"),
        dbname=_env("DB_DATABASE", default="cpat"),
        user=_env("DB_USER", default="cpat"),
        password=_env("DB_PASS", "DB_PASSWORD"),
        cursor_factory=psycopg2.extras.RealDictCursor,
    )


class TokenManager:
    def __init__(self) -> None:
        self.token = None
        self.rut = None
        self.oae_id = None
        self.perfil_id = None
        self.user_data = None

    def load_from_headers(self, headers) -> None:
        auth = headers.get("Authorization") or headers.get("authorization")
        if not auth:
            raise PermissionError("Unauthorized: falta header authorization")
        rut = headers.get("rut") or headers.get("Rut")
        if not rut:
            raise PermissionError("Unauthorized: falta header rut")
        self.token = auth.replace("Bearer ", "").strip()
        self.rut = rut
        self.oae_id = headers.get("oae") or headers.get("Oae") or ""
        self.perfil_id = headers.get("perfil") or headers.get("Perfil") or ""

    def fetch_userinfo(self) -> None:
        url = _env(
            "CLAVE_UNICA_USERINFO_URL",
            "CU_USERINFO_URL",
            default="https://accounts.claveunica.gob.cl/openid/userinfo/",
        )
        resp = requests.post(
            url, headers={"Authorization": f"Bearer {self.token}"}, timeout=10
        )
        if resp.status_code != 200:
            raise PermissionError("Unauthorized: token inválido o expirado")
        self.user_data = resp.json()

    def get_permissions(self):
        cu_rut = str(self.user_data["RolUnico"]["numero"])
        if cu_rut != str(self.rut):
            raise PermissionError("Unauthorized: RUT no coincide con el token")
        conn = _db_conn()
        try:
            cur = conn.cursor()
            use_full = bool(self.oae_id and self.perfil_id)
            if use_full:
                cur.execute(
                    """
                    SELECT rutas.ruta,
                           accesos.ver AS r, accesos.agregar AS w,
                           accesos.editar AS p, accesos.editar AS m,
                           accesos.borrar AS b, accesos.eliminar AS d,
                           accesos.validar_enviar AS ve, accesos.descargar AS dl
                    FROM cpat.usuarios
                    LEFT JOIN cpat.usuarios_instituciones_perfiles
                      ON usuarios.rut = usuarios_instituciones_perfiles.rut
                    LEFT JOIN cpat.perfiles
                      ON usuarios_instituciones_perfiles.perfil_id = perfiles.id
                    LEFT JOIN cpat.instituciones
                      ON usuarios_instituciones_perfiles.oae_id = instituciones.id
                    LEFT JOIN cpat.accesos ON perfiles.id = accesos.perfil_id
                    LEFT JOIN cpat.modulos ON accesos.modulo_id = modulos.id
                    LEFT JOIN cpat.rutas ON modulos.id = rutas.modulo_id
                    WHERE usuarios.rut = %s AND instituciones.id = %s
                      AND perfiles.id = %s AND usuarios.estado = TRUE
                    """,
                    (self.rut, self.oae_id, self.perfil_id),
                )
            else:
                cur.execute(
                    "SELECT * FROM cpat.usuarios WHERE rut = %s AND estado = TRUE",
                    (self.rut,),
                )
            results = cur.fetchall()
        finally:
            conn.close()
        if not results:
            raise PermissionError("Unauthorized: usuario no encontrado o inactivo")
        base = [{"path": f"/usuarios/{self.rut}", "permissions": ["r"]}] + _BASE_PERMISSIONS
        if not self.oae_id:
            return self.rut, base
        oae = "*" if self.perfil_id == "1" else self.oae_id
        permissions = []
        for row in results:
            ruta = row.get("ruta") if use_full else None
            if not ruta:
                continue
            ruta = ruta.replace("<rut>", self.rut).replace("<oae_id>", oae)
            all_access = row.get("r") and row.get("w") and row.get("m") and row.get("d")
            perms = (
                ["*"]
                if all_access
                else [k for k in ("r", "w", "p", "m", "b", "d", "ve", "dl") if row.get(k)]
            )
            if perms:
                permissions.append({"path": ruta, "permissions": perms})
        permissions.extend(base)
        return self.rut, permissions


@bp.post("/auth/login")
def login():
    body = request.get_json(silent=True) or {}
    code, state = body.get("code"), body.get("state")
    if not code or not state:
        return jsonify(detail="code y state requeridos"), 400
    token_url = _env(
        "CLAVE_UNICA_TOKEN_URL",
        "CU_TOKEN_URL",
        default="https://accounts.claveunica.gob.cl/openid/token",
    )
    resp = requests.post(
        token_url,
        data={
            "client_id": _env("CU_CLIENT_ID", "CLAVE_UNICA_CLIENT_ID"),
            "client_secret": _env("CU_CLIENT_SECRET", "CLAVE_UNICA_CLIENT_SECRET"),
            "redirect_uri": _env("REDIRECT_URL", "CLAVE_UNICA_REDIRECT_URI"),
            "grant_type": "authorization_code",
            "code": code,
            "state": state,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=15,
    )
    if resp.status_code != 200:
        return jsonify(detail=resp.json() if resp.content else "token error"), resp.status_code
    access_token = resp.json()["access_token"]
    info = requests.post(
        _env(
            "CLAVE_UNICA_USERINFO_URL",
            default="https://accounts.claveunica.gob.cl/openid/userinfo/",
        ),
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=10,
    )
    if info.status_code != 200:
        return jsonify(detail="Error obteniendo datos del usuario"), 502
    rut = str(info.json()["RolUnico"]["numero"])
    # El front manda este token a /usuarios y el resto de rutas jwt_required.
    return jsonify(token=create_access_token(identity=rut), rut=rut)


@bp.post("/auth/refresh")
def refresh():
    body = request.get_json(silent=True) or {}
    token = body.get("token")
    if not token:
        return jsonify(detail="token requerido"), 400
    try:
        data = decode_token(token, allow_expired=True)
        identity = data.get("sub")
        if identity is None:
            raise ValueError("sin subject")
    except Exception:
        return jsonify(detail="El token venció o no es válido"), 403
    return jsonify(token=create_access_token(identity=str(identity)))


@bp.post("/auth/local")
def local_login():
    """Solo ENVIRONMENT=local|dev|devel. Emite JWT de Flask para un RUT de la DB."""
    if os.getenv("ENVIRONMENT", "").lower() not in ("local", "dev", "devel"):
        return jsonify(detail="disabled"), 404
    body = request.get_json(silent=True) or {}
    rut = "".join(ch for ch in str(body.get("rut") or "") if ch.isdigit())
    if not rut:
        return jsonify(detail="rut requerido"), 400
    conn = _db_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT rut FROM cpat.usuarios WHERE rut::text = %s AND estado = TRUE",
            (rut,),
        )
        row = cur.fetchone()
    finally:
        conn.close()
    if not row:
        return jsonify(detail="usuario no encontrado o inactivo"), 404
    token = create_access_token(identity=str(row["rut"]))
    return jsonify(token=token, rut=str(row["rut"]))


@bp.post("/auth/verify")
def verify():
    tm = TokenManager()
    try:
        tm.load_from_headers(request.headers)
        tm.fetch_userinfo()
        rut, permissions = tm.get_permissions()
    except PermissionError as exc:
        return jsonify(detail=str(exc)), 403
    except Exception:
        logger.exception("verify error")
        return jsonify(detail="Unauthorized"), 403
    resp = jsonify(rut=rut, permissions=permissions)
    resp.headers["x-rut"] = str(rut)
    resp.headers["x-oae"] = tm.oae_id or ""
    resp.headers["x-perfil"] = tm.perfil_id or ""
    return resp, 200
