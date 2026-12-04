"""Integración contra un Postgres desechable: `just public-api-test-integration` lo levanta y lo baja.

Variables `TEST_DB_HOST`, `TEST_DB_PORT`, `TEST_DB_USER`, `TEST_DB_PASS` y `TEST_DB_NAME` (un usuario
administrador). El fixture borra y recrea el esquema `cpat` y el rol `cpat_public_api`: por eso la base tiene que
terminar en `_test`. Nunca se apunta a cpat_local ni a cpat_devel.
"""

import os
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient

from public_api.core.config import Settings
from public_api.main import create_app

PUBLIC_API = Path(__file__).resolve().parents[2]
FIXTURES_SQL = Path(__file__).parent / "sql" / "fixtures.sql"
DOC_BASE_DE_DATOS = PUBLIC_API / "docs" / "base_de_datos.md"
ROL = "cpat_public_api"
CLAVE_ROL = "clave-de-prueba"


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Todo lo de esta carpeta es `integration`: `pytest` a secas no lo corre."""
    for item in items:
        if "tests/integration/" in item.nodeid:
            item.add_marker(pytest.mark.integration)


def parametros_admin() -> dict[str, Any]:
    if "TEST_DB_HOST" not in os.environ:
        pytest.skip("Faltan las variables TEST_DB_*: usa `just public-api-test-integration`")
    nombre = os.environ["TEST_DB_NAME"]
    # Guarda: el fixture ejecuta DROP SCHEMA cpat CASCADE.
    if not nombre.endswith("_test"):
        pytest.fail(f"TEST_DB_NAME={nombre!r} no termina en _test: el fixture borraría el esquema cpat")
    return {
        "host": os.environ["TEST_DB_HOST"],
        "port": int(os.environ.get("TEST_DB_PORT", "5432")),
        "user": os.environ["TEST_DB_USER"],
        "password": os.environ["TEST_DB_PASS"],
        "dbname": nombre,
    }


def bloque_del_rol() -> str:
    """El SQL entre `-- inicio rol` y `-- fin rol` de docs/base_de_datos.md: el test y el documento no se separan."""
    encontrado = re.search(r"-- inicio rol\n(.*?)-- fin rol", DOC_BASE_DE_DATOS.read_text(encoding="utf-8"), re.S)
    assert encontrado, "docs/base_de_datos.md no tiene el bloque -- inicio rol / -- fin rol"
    # En el documento la clave es una variable de psql (`:'clave'`); aquí va como literal.
    return encontrado.group(1).replace(":'clave'", f"'{CLAVE_ROL}'")


@pytest.fixture(scope="session")
def base() -> dict[str, Any]:
    """Recrea el esquema cpat con el fixture y el rol con el bloque del documento. Devuelve los datos del admin."""
    admin = parametros_admin()
    with psycopg.connect(**admin, autocommit=True) as conn:
        conn.execute("DROP SCHEMA IF EXISTS cpat CASCADE")
        if conn.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (ROL,)).fetchone():
            conn.execute(f"DROP OWNED BY {ROL}")
            conn.execute(f"DROP ROLE {ROL}")
        conn.execute(FIXTURES_SQL.read_text(encoding="utf-8"))  # type: ignore[arg-type]  # texto fijo del repo
        conn.execute(bloque_del_rol())  # type: ignore[arg-type]
    return admin


def settings_api(base: dict[str, Any], **overrides: Any) -> Settings:
    """Los Settings de la API conectada como el rol (o como otro usuario, con overrides)."""
    valores: dict[str, Any] = {
        "environment": "test",
        "db_host": base["host"],
        "db_port": base["port"],
        "db_user": ROL,
        "db_pass": CLAVE_ROL,
        "db_database": base["dbname"],
        "force_https": False,
        "rate_limit_enabled": False,
        "transacciones_anio_min": 2024,
        # La institución 999 del stub tarda 2 s: el statement_timeout la corta antes.
        "db_statement_timeout_ms": 1000,
        "request_timeout_s": 5,
    }
    valores.update(overrides)
    return Settings(**valores)


@pytest.fixture
def client(base: dict[str, Any]) -> Iterator[TestClient]:
    # `with` corre el lifespan: al salir se cierra el pool de conexiones.
    with TestClient(create_app(settings_api(base))) as test_client:
        yield test_client


@pytest.fixture
def conexion_admin(base: dict[str, Any]) -> Iterator[psycopg.Connection[Any]]:
    """Para comparar con lo que hay en las tablas (solo lecturas)."""
    with psycopg.connect(**base, autocommit=True) as conn:
        yield conn


def ids(respuesta: Any) -> list[int]:
    return [fila["id"] for fila in respuesta.json()["data"]]
