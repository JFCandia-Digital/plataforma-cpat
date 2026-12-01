"""La spec versionada en `openapi/openapi.json`: `render_spec()` la genera siempre igual, sin depender del ambiente."""

import json
from pathlib import Path

from public_api.core.config import Settings
from public_api.main import create_app

# public-api/openapi/openapi.json (este archivo está en public-api/src/public_api/).
SPEC_PATH = Path(__file__).resolve().parents[2] / "openapi" / "openapi.json"


def render_spec() -> str:
    """La spec como texto estable: claves ordenadas, indentada y con tildes legibles.

    Los Settings son ficticios: la spec no depende de la base ni de las variables del ambiente.
    """
    settings = Settings(
        environment="test",
        db_host="spec",
        db_user="spec",
        db_pass="spec",  # noqa: S106 (no es una clave: la spec no se conecta a la base)
        db_database="spec",
        docs_enabled=True,
        force_https=False,
        rate_limit_enabled=False,
        otel_sdk_disabled=True,
    )
    spec = create_app(settings).openapi()
    return json.dumps(spec, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
