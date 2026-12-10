"""Request id, headers de seguridad, HTTPS, tope por petición, CORS, access log y el 500 de último recurso."""

import asyncio
import logging
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from public_api.main import create_app
from public_api.repositories.preguntas_respuestas import PreguntasRespuestasRepository
from tests.conftest import make_settings
from tests.fakes import FakePreguntasRepository, fila_pregunta

URL = "/api/v1/preguntas-respuestas"


def app_con(repo: Any, **settings: Any) -> FastAPI:
    app = create_app(make_settings(**settings))
    app.dependency_overrides[PreguntasRespuestasRepository] = lambda: repo
    return app


@pytest.fixture
def ok_client() -> TestClient:
    return TestClient(app_con(FakePreguntasRepository([fila_pregunta()])))


class SlowRepository:
    """La primera consulta (el validador de caché) ya tarda más que el tope."""

    async def validador(self) -> dict[str, Any]:
        await asyncio.sleep(5)
        return {}


class BrokenRepository:
    async def validador(self) -> dict[str, Any]:
        raise RuntimeError("password=secreto SELECT * FROM cpat.usuarios")


# --- request id ---


def test_valid_request_id_is_propagated(ok_client: TestClient) -> None:
    response = ok_client.get(URL, headers={"X-Request-ID": "abc.DEF-123_xyz"})

    assert response.headers["x-request-id"] == "abc.DEF-123_xyz"


@pytest.mark.parametrize("valor", ["corto", "con espacios 123", "x" * 129, "<script>alert(1)</script>"])
def test_invalid_request_id_is_replaced(ok_client: TestClient, valor: str) -> None:
    response = ok_client.get(URL, headers={"X-Request-ID": valor})

    assert response.headers["x-request-id"] != valor
    assert len(response.headers["x-request-id"]) == 32


def test_request_id_is_in_problem_body_and_header(ok_client: TestClient) -> None:
    response = ok_client.get("/no-existe", headers={"X-Request-ID": "pedido-12345"})

    assert response.json()["request_id"] == "pedido-12345"
    assert response.headers["x-request-id"] == "pedido-12345"


# --- headers de seguridad ---


def test_security_headers_on_data(ok_client: TestClient) -> None:
    headers = ok_client.get(URL).headers

    assert headers["x-content-type-options"] == "nosniff"
    assert headers["x-frame-options"] == "DENY"
    assert headers["referrer-policy"] == "no-referrer"
    assert headers["strict-transport-security"].startswith("max-age=")
    assert headers["content-security-policy"] == "default-src 'none'; frame-ancestors 'none'"
    assert "server" not in headers


@pytest.mark.parametrize("path", ["/docs", "/redoc"])
def test_docs_have_relaxed_csp(ok_client: TestClient, path: str) -> None:
    csp = ok_client.get(path).headers["content-security-policy"]

    assert "https://cdn.jsdelivr.net" in csp
    assert "'unsafe-inline'" in csp


def test_docs_disabled_do_not_get_relaxed_csp() -> None:
    client = TestClient(app_con(FakePreguntasRepository([]), docs_enabled=False))

    response = client.get("/docs")

    assert response.status_code == 404
    assert response.headers["content-security-policy"] == "default-src 'none'; frame-ancestors 'none'"


def test_errors_are_not_cached(ok_client: TestClient) -> None:
    assert ok_client.get("/no-existe").headers["cache-control"] == "no-store"
    assert ok_client.get(URL, params={"page": 1}).headers["cache-control"] == "no-store"


# --- HTTPS ---


def test_http_is_rejected_when_https_is_forced() -> None:
    client = TestClient(app_con(FakePreguntasRepository([]), force_https=True))

    response = client.get(URL)

    assert response.status_code == 400
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["code"] == "bad_request"
    assert response.headers["x-request-id"]


def test_https_passes_and_probes_are_exempt() -> None:
    app = app_con(FakePreguntasRepository([]), force_https=True)

    assert TestClient(app, base_url="https://testserver").get(URL).status_code == 200
    assert TestClient(app).get("/health").status_code == 200


# --- tope por petición ---


def test_request_timeout_is_503_problem() -> None:
    client = TestClient(app_con(SlowRepository(), request_timeout_s=0.1, db_statement_timeout_ms=50))

    response = client.get(URL, headers={"X-Request-ID": "lento-123456"})

    assert response.status_code == 503
    assert response.headers["content-type"] == "application/problem+json"
    assert response.headers["retry-after"] == "30"
    assert response.headers["x-request-id"] == "lento-123456"
    body = response.json()
    assert body["code"] == "request_timeout"
    assert body["request_id"] == "lento-123456"


# --- 500 ---


def test_unexpected_error_is_generic_500_with_headers() -> None:
    client = TestClient(app_con(BrokenRepository()), raise_server_exceptions=False)

    response = client.get(URL)

    assert response.status_code == 500
    assert response.headers["content-type"] == "application/problem+json"
    assert response.headers["x-request-id"]
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.json()["code"] == "internal_error"
    assert "secreto" not in response.text
    assert "SELECT" not in response.text


# --- CORS ---


def cors_client(**settings: Any) -> TestClient:
    return TestClient(app_con(FakePreguntasRepository([]), cors_allowed_origins="https://datos.gob.cl", **settings))


def test_cors_allowed_origin() -> None:
    response = cors_client().get(URL, headers={"Origin": "https://datos.gob.cl"})

    assert response.headers["access-control-allow-origin"] == "https://datos.gob.cl"
    assert "x-request-id" in response.headers["access-control-expose-headers"].lower()
    assert "access-control-allow-credentials" not in response.headers


def test_cors_other_origin_gets_no_allow_header() -> None:
    response = cors_client().get(URL, headers={"Origin": "https://malo.example"})

    assert "access-control-allow-origin" not in response.headers


def test_cors_preflight_only_get() -> None:
    client = cors_client()
    preflight = {"Origin": "https://datos.gob.cl", "Access-Control-Request-Method": "GET"}

    assert client.options(URL, headers=preflight).status_code == 200
    post = {**preflight, "Access-Control-Request-Method": "POST"}
    assert client.options(URL, headers=post).status_code == 400


@pytest.mark.parametrize("header", ["x-client-id", "if-none-match", "if-modified-since"])
def test_cors_preflight_accepts_the_headers_the_api_documents(header: str) -> None:
    """X-Client-Id (identifica al consumidor) y los de la caché condicional: sin ellos, el navegador no los manda."""
    preflight = {
        "Origin": "https://datos.gob.cl",
        "Access-Control-Request-Method": "GET",
        "Access-Control-Request-Headers": header,
    }

    response = cors_client().options(URL, headers=preflight)

    assert response.status_code == 200
    assert header in response.headers["access-control-allow-headers"].lower()


def test_cors_postman_headers_need_wildcard() -> None:
    preflight = {
        "Origin": "https://datos.gob.cl",
        "Access-Control-Request-Method": "GET",
        "Access-Control-Request-Headers": "cache-control,postman-token",
    }

    assert cors_client().options(URL, headers=preflight).status_code == 400
    assert cors_client(cors_allowed_headers="*").options(URL, headers=preflight).status_code == 200


def test_without_origins_there_is_no_cors(ok_client: TestClient) -> None:
    response = ok_client.get(URL, headers={"Origin": "https://datos.gob.cl"})

    assert "access-control-allow-origin" not in response.headers


# --- access log y X-Client-Id ---


def access_records(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    return [r for r in caplog.records if r.name == "public_api.access"]


@pytest.mark.parametrize(("valor", "esperado"), [("mi-app.v2", "mi-app.v2"), ("no valido!", "invalid"), (None, None)])
def test_client_id_in_access_log(
    ok_client: TestClient, caplog: pytest.LogCaptureFixture, valor: str | None, esperado: str | None
) -> None:
    headers = {"X-Client-Id": valor} if valor else {}
    with caplog.at_level(logging.INFO, logger="public_api.access"):
        response = ok_client.get(URL, params={"q": "pago"}, headers=headers)

    assert response.status_code == 200
    (record,) = access_records(caplog)
    assert record.client_id == esperado  # type: ignore[attr-defined]
    assert record.status == 200  # type: ignore[attr-defined]
    assert record.query == "q=pago"  # type: ignore[attr-defined]
    assert record.levelno == logging.INFO


@pytest.mark.parametrize(("path", "nivel"), [("/no-existe", logging.INFO), (URL + "?page=1", logging.WARNING)])
def test_access_log_level(ok_client: TestClient, caplog: pytest.LogCaptureFixture, path: str, nivel: int) -> None:
    with caplog.at_level(logging.INFO, logger="public_api.access"):
        ok_client.get(path)

    assert access_records(caplog)[0].levelno == nivel


def test_500_is_logged_as_error(caplog: pytest.LogCaptureFixture) -> None:
    client = TestClient(app_con(BrokenRepository()), raise_server_exceptions=False)
    with caplog.at_level(logging.INFO):
        client.get(URL)

    assert access_records(caplog)[0].levelno == logging.ERROR
    assert any(r.name == "public_api" and r.exc_info for r in caplog.records)
