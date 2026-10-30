"""Cache Redis de listados que llenan tablas y de GET anidados (instituciones, usuarios,
perfiles, grupos, periodos, procedimientos, formulario, documentos).

La clave incluye oae + perfil + query para no mezclar recortes por rol.
TTL corto. Toda escritura de esa entidad invalida el prefijo.
No cachear /estado-periodo (es sesión, no tabla).
"""

import logging
import os

from backend.shared.db_connector.connector import Cache

logger = logging.getLogger(__name__)

LIST_TTL = int(os.getenv("LIST_CACHE_TTL", "180"))
REDIS_HOST = os.getenv("REDIS_HOST")
REDIS_PORT = os.getenv("REDIS_PORT")

cache = Cache(REDIS_HOST, REDIS_PORT, ttl=LIST_TTL, bd=10)


def _plain(extra) -> dict:
    out = {}
    if not extra:
        return out
    items = extra.items() if hasattr(extra, "items") else []
    for key, value in items:
        if value is None:
            continue
        out[str(key)] = str(value)
    return out


def make_key(resource: str, headers: dict, extra=None) -> str:
    headers = headers or {}
    oae = headers.get("oae") or headers.get("Oae") or ""
    perfil = headers.get("perfil") or headers.get("Perfil") or ""
    bits = [f"{k}={v}" for k, v in sorted(_plain(extra).items())]
    return f"list:{resource}:oae={oae}:perfil={perfil}:{';'.join(bits)}"


def table_get(resource: str, headers: dict, extra, loader):
    key = make_key(resource, headers, extra)
    try:
        hit = cache.get_dict(key)
        if isinstance(hit, dict) and "payload" in hit:
            logger.info(f"list cache hit {key}")
            return hit["payload"], int(hit.get("status") or 200)
    except Exception:
        logger.exception(f"list cache get {key}")
    body, status = loader()
    try:
        if status == 200:
            cache.set_dict(key, {"payload": body, "status": status})
    except Exception:
        logger.exception(f"list cache set {key}")
    return body, status


def bust_tables(*resources: str):
    """Invalida list:<recurso>:* y caches hermanas de caracterización."""
    prefixes = []
    for resource in resources:
        prefixes.append(f"list:{resource}:")
        if resource == "instituciones":
            prefixes.extend(["instituciones_", "pas_filter_"])
    try:
        client = cache.r
        if client is None:
            return
        for prefix in prefixes:
            for key in client.scan_iter(f"{prefix}*"):
                cache.remove(key)
    except Exception:
        logger.exception(f"list cache bust {resources}")
