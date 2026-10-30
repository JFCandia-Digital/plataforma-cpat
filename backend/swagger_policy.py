"""Swagger UI (flask-smorest) y la CSP de Talisman.

Devel registra la UI en GET /docs. Cert añade Talisman: si `default-src` queda
solo `'self'`, el HTML carga en blanco y la consola dice que
`cdn.jsdelivr.net` está bloqueado.

No desactivar Talisman ni relajar CSP “a ojo” en app.py. Esta política es la
fuente; los tests la leen.
"""

from __future__ import annotations

import os

SWAGGER_UI_CDN = "https://cdn.jsdelivr.net"
SWAGGER_UI_DIST = "https://cdn.jsdelivr.net/npm/swagger-ui-dist/"
OPENAPI_URL_PREFIX = "/"
OPENAPI_SWAGGER_UI_PATH = "/docs"
# Bookmark del empaquetado anterior (OPENAPI_URL_PREFIX=/docs-spec).
LEGACY_SWAGGER_PATHS = ("/docs-spec", "/docs-spec/docs")


def docs_habilitados() -> bool:
    """Swagger expone el mapa completo de la API. Cert y producción no lo publican."""
    return os.getenv("ENVIRONMENT", "").lower() in ("local", "dev", "devel")


def openapi_app_config() -> dict[str, str]:
    config = {
        "API_TITLE": "CPAT API",
        "API_VERSION": "v1",
        "OPENAPI_VERSION": "3.0.3",
    }
    # Sin OPENAPI_URL_PREFIX flask-smorest no registra /openapi.json ni /docs
    if docs_habilitados():
        config.update(
            {
                "OPENAPI_URL_PREFIX": OPENAPI_URL_PREFIX,
                "OPENAPI_SWAGGER_UI_PATH": OPENAPI_SWAGGER_UI_PATH,
                "OPENAPI_SWAGGER_UI_URL": SWAGGER_UI_DIST,
            }
        )
    return config


def talisman_csp() -> dict[str, list[str]]:
    """CSP del proceso API. El SPA tiene la suya en nginx; esto solo cubre HTML de Flask."""
    policy = {
        "default-src": ["'self'", "*.digital.gob.cl"],
        "script-src": ["'self'"],
        "style-src": ["'self'"],
        "img-src": ["'self'", "data:"],
        "font-src": ["'self'", "data:"],
        "connect-src": ["'self'"],
        "frame-ancestors": ["'self'", "*.digital.gob.cl"],
    }
    # CDN e inline solo los pide swagger-ui: con /docs apagado no se abren
    if docs_habilitados():
        for directive in ("script-src", "style-src"):
            policy[directive] += ["'unsafe-inline'", SWAGGER_UI_CDN]
        for directive in ("img-src", "font-src", "connect-src"):
            policy[directive].append(SWAGGER_UI_CDN)
    return policy


def csp_header(policy: dict[str, list[str]] | None = None) -> str:
    policy = policy or talisman_csp()
    return "; ".join(f"{directive} {' '.join(sources)}" for directive, sources in policy.items())


def _csp_directive(header: str, name: str) -> str | None:
    needle = name.lower() + " "
    for part in header.split(";"):
        chunk = part.strip().lower()
        if chunk.startswith(needle) or chunk == name.lower():
            return chunk
    return None


def csp_allows_swagger_ui(header: str) -> tuple[bool, str]:
    """Si el navegador puede pintar swagger-ui-dist (CDN + inline + source maps)."""
    text = (header or "").lower()
    if not text.strip():
        return False, "sin Content-Security-Policy (con Talisman siempre hay header)"
    if "cdn.jsdelivr.net" not in text:
        return False, "CSP no admite cdn.jsdelivr.net — la UI queda en blanco"
    if "unsafe-inline" not in text:
        return False, "CSP bloquea el script inline con que flask-smorest arranca SwaggerUI"
    connect = _csp_directive(text, "connect-src")
    if connect and "cdn.jsdelivr.net" not in connect:
        return False, (
            "connect-src no admite cdn.jsdelivr.net — DevTools pide swagger-ui.css.map "
            "y la consola marca un rojo (la UI igual pinta)"
        )
    return True, "CSP admite swagger-ui"


def install_swagger_aliases(app) -> None:
    """GET /docs-spec y /docs-spec/docs → /docs. No es una segunda UI."""
    from flask import redirect

    if not docs_habilitados():
        return

    def _to_docs():
        return redirect("/docs", code=302)

    for path in LEGACY_SWAGGER_PATHS:
        endpoint = "swagger_legacy_" + path.strip("/").replace("/", "_")
        app.add_url_rule(path, endpoint=endpoint, view_func=_to_docs)
