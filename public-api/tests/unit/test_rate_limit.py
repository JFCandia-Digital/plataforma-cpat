"""Rate limit por IP: 429, headers RateLimit-*, límite propio de transacciones, X-Client-Id e IP real tras el proxy."""

import logging
import socket
import time
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from public_api.core import rate_limit
from public_api.main import create_app
from public_api.repositories.preguntas_respuestas import PreguntasRespuestasRepository
from public_api.repositories.transacciones import TransaccionesRepository
from tests.conftest import make_settings
from tests.fakes import FakePreguntasRepository, FakeTransaccionesRepository, fila_pregunta, fila_transaccion

PREGUNTAS = "/api/v1/preguntas-respuestas"
TRANSACCIONES = "/api/v1/instituciones/id/604/transacciones"
TX_POR_CODIGO = "/api/v1/instituciones/codigo/PE-SUP-00604/transacciones"
TX_PARAMS = {"anio": 2025}


def app_con_limite(**settings: Any) -> FastAPI:
    app = create_app(make_settings(rate_limit_enabled=True, **settings))
    app.dependency_overrides[PreguntasRespuestasRepository] = lambda: FakePreguntasRepository([fila_pregunta()])
    app.dependency_overrides[TransaccionesRepository] = lambda: FakeTransaccionesRepository([fila_transaccion()])
    return app


def restantes(response: Any) -> int:
    return int(response.headers["ratelimit-remaining"])


def test_headers_on_data_responses() -> None:
    response = TestClient(app_con_limite(rate_limit_default="5/minute")).get(PREGUNTAS)

    assert response.status_code == 200
    assert response.headers["ratelimit-limit"] == "5"
    assert response.headers["ratelimit-remaining"] == "4"
    assert 0 <= int(response.headers["ratelimit-reset"]) <= 60
    assert "retry-after" not in response.headers


def test_headers_also_on_errors_but_not_on_probes() -> None:
    client = TestClient(app_con_limite(rate_limit_default="5/minute"))

    invalida = client.get(PREGUNTAS, params={"page": 1})
    assert invalida.status_code == 422
    assert invalida.headers["ratelimit-remaining"] == "4"
    assert "ratelimit-limit" not in client.get("/health").headers


def test_over_the_limit_is_429_problem() -> None:
    client = TestClient(app_con_limite(rate_limit_default="2/minute"))
    client.get(PREGUNTAS)
    client.get(PREGUNTAS)

    response = client.get(PREGUNTAS, headers={"X-Request-ID": "limite-123456"})

    assert response.status_code == 429
    assert response.headers["content-type"] == "application/problem+json"
    assert response.headers["ratelimit-remaining"] == "0"
    assert 1 <= int(response.headers["retry-after"]) <= 60
    assert response.headers["x-request-id"] == "limite-123456"
    assert response.json()["code"] == "rate_limited"
    assert response.json()["status"] == 429
    assert "2 solicitudes por minuto" in response.json()["detail"]


def test_429_is_logged_as_warning(caplog: pytest.LogCaptureFixture) -> None:
    client = TestClient(app_con_limite(rate_limit_default="1/minute"))
    client.get(PREGUNTAS)
    with caplog.at_level(logging.INFO, logger="public_api.access"):
        client.get(PREGUNTAS)

    ultimo = [r for r in caplog.records if r.name == "public_api.access"][-1]
    assert (ultimo.status, ultimo.levelno) == (429, logging.WARNING)  # type: ignore[attr-defined]


def test_transacciones_has_its_own_lower_limit() -> None:
    client = TestClient(app_con_limite(rate_limit_default="10/minute", rate_limit_transacciones="2/minute"))

    primera = client.get(TRANSACCIONES, params=TX_PARAMS)
    assert primera.status_code == 200
    # Se muestra el límite más cerca de agotarse: el de transacciones.
    assert (primera.headers["ratelimit-limit"], restantes(primera)) == ("2", 1)
    assert client.get(TRANSACCIONES, params=TX_PARAMS).status_code == 200
    assert client.get(TRANSACCIONES, params=TX_PARAMS).status_code == 429

    # El límite general sigue con cupo: 3 transacciones + esta = 4 de 10.
    otra = client.get(PREGUNTAS)
    assert otra.status_code == 200
    assert (otra.headers["ratelimit-limit"], restantes(otra)) == ("10", 6)


def test_both_transacciones_routes_share_their_limit() -> None:
    client = TestClient(app_con_limite(rate_limit_default="10/minute", rate_limit_transacciones="2/minute"))

    assert client.get(TRANSACCIONES, params=TX_PARAMS).status_code == 200
    por_codigo = client.get(TX_POR_CODIGO, params=TX_PARAMS)
    assert (por_codigo.status_code, por_codigo.headers["ratelimit-limit"], restantes(por_codigo)) == (200, "2", 0)
    assert client.get(TX_POR_CODIGO, params=TX_PARAMS).status_code == 429


def test_changing_client_id_does_not_reset_the_counter() -> None:
    client = TestClient(app_con_limite(rate_limit_default="2/minute"))

    client.get(PREGUNTAS, headers={"X-Client-Id": "app-uno"})
    client.get(PREGUNTAS, headers={"X-Client-Id": "app-dos"})

    assert client.get(PREGUNTAS, headers={"X-Client-Id": "app-tres"}).status_code == 429


def test_each_ip_has_its_own_counter() -> None:
    app = app_con_limite(rate_limit_default="1/minute")

    assert TestClient(app, client=("10.0.0.1", 1000)).get(PREGUNTAS).status_code == 200
    assert TestClient(app, client=("10.0.0.2", 1000)).get(PREGUNTAS).status_code == 200
    assert TestClient(app, client=("10.0.0.1", 1000)).get(PREGUNTAS).status_code == 429


def test_disabled_rate_limit_has_no_headers() -> None:
    app = create_app(make_settings(rate_limit_enabled=False, rate_limit_default="1/minute"))
    app.dependency_overrides[PreguntasRespuestasRepository] = lambda: FakePreguntasRepository([])
    client = TestClient(app)
    client.get(PREGUNTAS)

    response = client.get(PREGUNTAS)

    assert response.status_code == 200
    assert "ratelimit-limit" not in response.headers


def test_storage_failure_lets_the_request_through(caplog: pytest.LogCaptureFixture) -> None:
    app = app_con_limite()

    async def falla(*_args: object) -> bool:
        raise ConnectionError("redis caído")

    app.state.rate_limiter.limiter.hit = falla
    with caplog.at_level(logging.WARNING, logger="public_api"):
        response = TestClient(app).get(PREGUNTAS)

    assert response.status_code == 200
    assert "ratelimit-limit" not in response.headers
    assert any("Rate limit sin storage" in r.getMessage() for r in caplog.records)


def test_redis_that_does_not_answer_lets_the_request_through(
    caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Con la librería real: un puerto que acepta la conexión y nunca contesta (red cortada, failover)."""
    monkeypatch.setattr(rate_limit, "TIEMPO_MAX_STORAGE_S", 0.2)
    with socket.socket() as mudo:
        mudo.bind(("127.0.0.1", 0))
        mudo.listen()  # el kernel completa la conexión, pero nadie lee ni responde
        puerto = mudo.getsockname()[1]
        app = app_con_limite(rate_limit_storage_uri=SecretStr(f"async+redis://127.0.0.1:{puerto}"))

        inicio = time.monotonic()
        with caplog.at_level(logging.WARNING, logger="public_api"):
            response = TestClient(app).get(PREGUNTAS)
        demora = time.monotonic() - inicio

    assert response.status_code == 200
    assert "ratelimit-limit" not in response.headers
    assert demora < 2
    assert any("Rate limit sin storage" in r.getMessage() for r in caplog.records)


# --- IP real detrás del proxy (uvicorn --proxy-headers) ---

PROXY = "10.0.0.9"


def detras_del_proxy(app: FastAPI, ip_conexion: str) -> TestClient:
    return TestClient(ProxyHeadersMiddleware(app, trusted_hosts=[PROXY]), client=(ip_conexion, 1000))


def test_forwarded_for_from_untrusted_ip_is_ignored() -> None:
    app = app_con_limite(rate_limit_default="2/minute")
    atacante = detras_del_proxy(app, "198.51.100.5")

    atacante.get(PREGUNTAS, headers={"X-Forwarded-For": "1.2.3.4"})
    atacante.get(PREGUNTAS, headers={"X-Forwarded-For": "5.6.7.8"})

    # Las dos contaron para 198.51.100.5, no para las IPs inventadas.
    assert atacante.get(PREGUNTAS).status_code == 429


def test_trusted_proxy_counts_the_last_untrusted_ip() -> None:
    app = app_con_limite(rate_limit_default="2/minute")
    alb = detras_del_proxy(app, PROXY)

    # El cliente puede inventar el primer valor; el proxy agrega a la derecha la IP real.
    alb.get(PREGUNTAS, headers={"X-Forwarded-For": "6.6.6.6, 203.0.113.7"})
    alb.get(PREGUNTAS, headers={"X-Forwarded-For": "7.7.7.7, 203.0.113.7"})

    assert alb.get(PREGUNTAS, headers={"X-Forwarded-For": "8.8.8.8, 203.0.113.7"}).status_code == 429
    assert alb.get(PREGUNTAS, headers={"X-Forwarded-For": "203.0.113.99"}).status_code == 200
