"""Única conexión a Valkey.

Firma prende TLS con SPRING_DATA_REDIS_SSL_ENABLED y lee usuario y contraseña
del secreto de ElastiCache (infra-ctw-firma staging/us-west-2/helm/ra-backend-values.yaml,
líneas 59 y 95-100). Aquí eso es REDIS_SSL más REDIS_HOST, REDIS_USERNAME y
REDIS_PASSWORD. Si hay host, no se usa REDIS_URL: un carácter reservado de la
contraseña no tiene que ir codificado en la URL.
"""

from __future__ import annotations

import os
from urllib.parse import quote_plus

from redis import Redis


def _activado(nombre: str) -> bool:
    return os.getenv(nombre, "").strip().lower() in {"1", "true", "yes"}


def _puerto() -> int:
    try:
        return int(os.getenv("REDIS_PORT") or 6379)
    except (TypeError, ValueError):
        return 6379


def _indice(db) -> int:
    try:
        return int(db)
    except (TypeError, ValueError):
        return 0


def get_redis_url() -> str | None:
    """URL para quien solo acepta una cadena (Flask-Caching). Codifica la contraseña."""
    explicita = (os.getenv("REDIS_URL") or "").strip()
    host = (os.getenv("REDIS_HOST") or "").strip()
    if not host:
        return explicita or None
    usuario = quote_plus(os.getenv("REDIS_USERNAME") or "")
    clave = quote_plus(os.getenv("REDIS_PASSWORD") or "")
    esquema = "rediss" if _activado("REDIS_SSL") else "redis"
    credencial = ""
    if usuario or clave:
        credencial = f"{usuario}:{clave}@"
    return f"{esquema}://{credencial}{host}:{_puerto()}/0"


def get_redis(db: int = 0, decode_responses: bool = True) -> Redis:
    host = (os.getenv("REDIS_HOST") or "").strip()
    clave = os.getenv("REDIS_PASSWORD") or None
    usuario = (os.getenv("REDIS_USERNAME") or "").strip() or None
    if host or clave:
        return Redis(
            host=host or "localhost",
            port=_puerto(),
            username=usuario,
            password=clave,
            db=_indice(db),
            ssl=_activado("REDIS_SSL"),
            decode_responses=decode_responses,
        )
    url = (os.getenv("REDIS_URL") or "").strip()
    if url:
        return Redis.from_url(url, db=_indice(db), decode_responses=decode_responses)
    return Redis(host="localhost", port=6379, db=_indice(db), decode_responses=decode_responses)
