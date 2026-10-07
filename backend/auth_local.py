"""Ayuda de laptop (cert/local). No es el módulo de autenticación.

El login real es ``backend.modules.autenticacion`` (GET /oauth, GET /callback/claveunica,
POST /refresh) — el mismo contrato que ``projects/autenticacion`` en devel.

POST /auth/local solo emite un JWT Flask si ENVIRONMENT=local|dev|devel. En cert (cluster)
responde 404. Sirve cuando ClaveÚnica no tiene registrado el redirect de localhost.
"""

from __future__ import annotations

import os

from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token

bp = Blueprint("cpat_auth_local", __name__)


@bp.post("/auth/local")
def local_login():
    if os.getenv("ENVIRONMENT", "").lower() not in ("local", "dev", "devel"):
        return jsonify(detail="disabled"), 404
    body = request.get_json(silent=True) or {}
    rut = "".join(ch for ch in str(body.get("rut") or "") if ch.isdigit())
    if not rut:
        return jsonify(detail="rut requerido"), 400
    from backend.shared.db_connector.connector import DbConnector

    with DbConnector() as cursor:
        row = cursor.execute(
            "SELECT rut FROM cpat.usuarios WHERE rut::text = %s AND estado = TRUE",
            (rut,),
        ).fetchone()
    if not row:
        return jsonify(detail="usuario no encontrado o inactivo"), 404
    identity = str(row["rut"])
    return jsonify(token=create_access_token(identity=identity), rut=identity)
