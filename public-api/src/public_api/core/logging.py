"""Logs en JSON, una línea por evento, con el request id y el trace id para enlazarlos en Grafana."""

import logging

from opentelemetry import trace
from pythonjsonlogger.json import JsonFormatter

from public_api.core.config import Settings
from public_api.core.context import get_request_id

SERVICE = "cpat-public-api"


class ContextFilter(logging.Filter):
    """Agrega a cada registro el request id, el trace/span id de OpenTelemetry, el servicio y el ambiente."""

    def __init__(self, environment: str) -> None:
        super().__init__()
        self.environment = environment

    def filter(self, record: logging.LogRecord) -> bool:
        span = trace.get_current_span().get_span_context()
        # "0" fuera de un span: Grafana enlaza trazas y logs por estos campos.
        record.request_id = get_request_id()
        record.trace_id = format(span.trace_id, "032x") if span.is_valid else "0"
        record.span_id = format(span.span_id, "016x") if span.is_valid else "0"
        record.service = SERVICE
        record.environment = self.environment
        return True


class PublicApiHandler(logging.StreamHandler):  # type: ignore[type-arg]
    """El handler de la API, para reconocerlo y reemplazarlo sin tocar otros (por ejemplo, los de pytest)."""


def configure_logging(settings: Settings) -> None:
    handler = PublicApiHandler()
    handler.setFormatter(
        JsonFormatter(
            "%(asctime)s %(levelname)s %(name)s %(message)s",
            rename_fields={"levelname": "level", "asctime": "time"},
        )
    )
    handler.addFilter(ContextFilter(settings.environment))

    root = logging.getLogger()
    for viejo in [h for h in root.handlers if isinstance(h, PublicApiHandler)]:
        root.removeHandler(viejo)
    root.addHandler(handler)
    root.setLevel(settings.log_level.upper())

    # Los logs de uvicorn salen por el mismo handler, en JSON.
    for name in ("uvicorn", "uvicorn.error"):
        uvicorn_logger = logging.getLogger(name)
        uvicorn_logger.handlers.clear()
        uvicorn_logger.propagate = True
    # El access log es el nuestro (public_api.access): el de uvicorn queda mudo aunque falte --no-access-log.
    uvicorn_access = logging.getLogger("uvicorn.access")
    uvicorn_access.handlers.clear()
    uvicorn_access.propagate = False
