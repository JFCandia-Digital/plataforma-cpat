import io
import json
import logging
from typing import Any

import pytest
from fastapi.testclient import TestClient
from opentelemetry.sdk.metrics.export import ConsoleMetricExporter
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from public_api.core import telemetry
from public_api.core.logging import PublicApiHandler
from public_api.main import create_app
from public_api.repositories.preguntas_respuestas import PreguntasRespuestasRepository
from tests.conftest import make_settings
from tests.fakes import FakePreguntasRepository


def api_handler() -> PublicApiHandler:
    (handler,) = [h for h in logging.getLogger().handlers if isinstance(h, PublicApiHandler)]
    return handler


def test_logs_are_json_with_context() -> None:
    app = create_app(make_settings(environment="test"))
    app.dependency_overrides[PreguntasRespuestasRepository] = lambda: FakePreguntasRepository([])
    salida = io.StringIO()
    api_handler().setStream(salida)

    TestClient(app).get("/cpat/v1/preguntas-respuestas", headers={"X-Request-ID": "log-123456"})

    lineas = [json.loads(linea) for linea in salida.getvalue().splitlines()]
    acceso = next(linea for linea in lineas if linea["name"] == "public_api.access")
    assert acceso["request_id"] == "log-123456"
    assert acceso["service"] == "cpat-public-api"
    assert acceso["environment"] == "test"
    assert acceso["level"] == "INFO"
    assert {"trace_id", "span_id", "time", "status", "duration_ms", "client_ip"} <= set(acceso)


def test_configure_logging_keeps_other_handlers() -> None:
    otro = logging.NullHandler()
    logging.getLogger().addHandler(otro)
    try:
        create_app(make_settings())
        create_app(make_settings())

        assert otro in logging.getLogger().handlers
        assert len([h for h in logging.getLogger().handlers if isinstance(h, PublicApiHandler)]) == 1
    finally:
        logging.getLogger().removeHandler(otro)


def test_uvicorn_logs_go_through_root() -> None:
    create_app(make_settings())

    assert logging.getLogger("uvicorn.error").handlers == []
    assert logging.getLogger("uvicorn.error").propagate
    assert not logging.getLogger("uvicorn.access").hasHandlers()


def test_telemetry_off_by_default() -> None:
    app = create_app(make_settings())

    assert not getattr(app, "_is_instrumented_by_opentelemetry", False)


def test_telemetry_on_traces_data_routes_but_not_probes(monkeypatch: pytest.MonkeyPatch) -> None:
    spans = InMemorySpanExporter()
    monkeypatch.setattr(telemetry, "OTLPSpanExporter", lambda: spans)
    monkeypatch.setattr(telemetry, "OTLPMetricExporter", lambda: ConsoleMetricExporter(out=io.StringIO()))
    app = create_app(make_settings(otel_sdk_disabled=False))
    app.dependency_overrides[PreguntasRespuestasRepository] = lambda: FakePreguntasRepository([])
    client = TestClient(app)

    client.get("/health")
    client.get("/cpat/v1/preguntas-respuestas")
    from opentelemetry import trace

    provider: Any = trace.get_tracer_provider()
    provider.force_flush()

    rutas = {span.attributes.get("http.route") for span in spans.get_finished_spans() if span.attributes}
    assert "/cpat/v1/preguntas-respuestas" in rutas
    assert "/health" not in rutas
