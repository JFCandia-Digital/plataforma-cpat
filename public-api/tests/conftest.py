import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from public_api.core.config import Settings
from public_api.main import create_app

# Variables que Settings podría leer del entorno de quien corre los tests.
ENV_VARS = ("ENVIRONMENT", "TIME_ZONE", "FORCE_HTTPS", "OTEL_SDK_DISABLED")


@pytest.fixture(autouse=True)
def clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Cada test parte sin variables de la API en el entorno."""
    import os

    for name in list(os.environ):
        if name.startswith(("PUBLIC_API_", "DB_")) or name in ENV_VARS:
            monkeypatch.delenv(name)


def make_settings(**overrides: object) -> Settings:
    # Puerto 1: nadie escucha ahí, así que la base "no está".
    values: dict[str, object] = {
        "db_host": "127.0.0.1",
        "db_port": 1,
        "db_user": "test",
        "db_pass": "test",
        "db_database": "test",
        # TestClient usa http://testserver: los tests de HTTPS lo activan explícitamente.
        "force_https": False,
        # Varios tests hacen muchas peticiones a la misma app: el rate limit se activa solo donde se prueba.
        "rate_limit_enabled": False,
    }
    values.update(overrides)
    return Settings(**values)  # type: ignore[arg-type]


@pytest.fixture
def app() -> FastAPI:
    return create_app(make_settings())


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app)
