"""Producción según la convención de infra.

helm-deploy usa el directorio production/ (VALUES_DIR). Los values dejan
ENV=production. El código viejo comparaba con la cadena prod.
"""

from __future__ import annotations

import os


def es_produccion(valor: str | None = None) -> bool:
    if valor is None:
        valor = os.getenv("ENV") or ""
    return str(valor).strip().lower() in {"prod", "production"}
