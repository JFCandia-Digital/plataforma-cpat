"""Deriva: la base local real (cpat_devel en este equipo) comparada con lo que espera el código.

Solo lecturas, conectado con el rol de la API (`PUBLIC_API_DB_*` del `.env` de la raíz del monorepo). Se corre con
`just public-api-drift`. Si falla, la API no funcionaría contra esa base: el mensaje dice qué migración falta o qué
permiso hay que dar.
"""

import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import psycopg
import pytest

ENV_RAIZ = Path(__file__).resolve().parents[3] / ".env"
# Desde el notebook la base está en localhost (en compose, la API la ve como host.docker.internal).
HOST_POR_DEFECTO = "127.0.0.1"


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Todo lo de esta carpeta es `db_real`: `pytest` a secas no lo corre."""
    for item in items:
        if "tests/db_real/" in item.nodeid:
            item.add_marker(pytest.mark.db_real)


def variables_de_la_api() -> dict[str, str]:
    """Solo las `PUBLIC_API_DB_*` del `.env` (no se carga el archivo completo en el entorno)."""
    valores: dict[str, str] = {}
    if ENV_RAIZ.exists():
        for linea in ENV_RAIZ.read_text(encoding="utf-8").splitlines():
            nombre, separador, valor = linea.partition("=")
            if separador and nombre.strip().startswith("PUBLIC_API_DB_"):
                valores[nombre.strip()] = valor.strip().strip("'\"")
    # Lo que venga en el entorno manda sobre el archivo.
    valores.update({k: v for k, v in os.environ.items() if k.startswith("PUBLIC_API_DB_")})
    return valores


# Se leen al importar: el fixture autouse `clean_env` borra las PUBLIC_API_* del entorno antes de cada test.
VARIABLES = variables_de_la_api()


@pytest.fixture(scope="session")
def conexion() -> Iterator[psycopg.Connection[Any]]:
    faltan = {"PUBLIC_API_DB_USER", "PUBLIC_API_DB_PASS", "PUBLIC_API_DB_DATABASE"} - set(VARIABLES)
    if faltan:
        pytest.skip(f"Faltan {sorted(faltan)} en el .env de la raíz")
    with psycopg.connect(
        host=VARIABLES.get("PUBLIC_API_DB_HOST", HOST_POR_DEFECTO),
        port=int(VARIABLES.get("PUBLIC_API_DB_PORT", "5432")),
        user=VARIABLES["PUBLIC_API_DB_USER"],
        password=VARIABLES["PUBLIC_API_DB_PASS"],
        dbname=VARIABLES["PUBLIC_API_DB_DATABASE"],
        autocommit=True,
        # Solo lectura también a nivel de sesión, por si el rol no lo trae por defecto.
        options="-c default_transaction_read_only=on",
    ) as conn:
        yield conn
