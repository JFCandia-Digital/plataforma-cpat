import asyncio
from collections.abc import AsyncIterator, MutableMapping
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI
from sqlalchemy.ext.asyncio import AsyncConnection

from public_api.db.session import build_url, get_connection, session_statements
from public_api.repositories import Conexion
from tests.conftest import make_settings

SRC = Path(__file__).resolve().parents[2] / "src" / "public_api"


def test_session_is_read_only_with_timeout_and_schema() -> None:
    statements = session_statements(make_settings(db_statement_timeout_ms=1234))

    assert "SET default_transaction_read_only TO on" in statements
    assert "SET statement_timeout TO 1234" in statements
    assert "SET search_path TO cpat" in statements
    assert "SET application_name TO 'cpat-public-api'" in statements
    assert "SET DateStyle TO 'ISO, YMD'" in statements


def test_url_has_no_options() -> None:
    url = build_url(make_settings(db_target_session_attrs="read-write"))

    assert "options" not in url.query
    assert url.query == {"target_session_attrs": "read-write"}
    assert url.drivername == "postgresql+psycopg"


def test_url_without_target_session_attrs_has_empty_query() -> None:
    assert build_url(make_settings()).query == {}


class EngineQueAnota:
    """Engine falso: anota cuándo se pide la conexión al pool y cuándo vuelve."""

    def __init__(self, eventos: list[str]) -> None:
        self.eventos = eventos

    @asynccontextmanager
    async def connect(self) -> AsyncIterator[object]:
        self.eventos.append("pide conexión")
        yield object()
        self.eventos.append("devuelve conexión")


async def orden_de_una_peticion(dependencia: Any) -> list[str]:
    eventos: list[str] = []
    app = FastAPI()
    app.state.engine = EngineQueAnota(eventos)

    @app.get("/")
    async def ruta(connection: dependencia) -> dict[str, int]:
        eventos.append("endpoint")
        return {"ok": 1}

    async def receive() -> dict[str, Any]:
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message: MutableMapping[str, Any]) -> None:
        if message["type"] == "http.response.start":
            eventos.append("empieza a enviar")

    scope = {"type": "http", "method": "GET", "path": "/", "headers": [], "query_string": b"", "app": app}
    await app(scope, receive, send)
    return eventos


def test_connection_goes_back_to_the_pool_before_sending_the_response() -> None:
    """Una página de registros pesa ~560 KB: si la conexión esperara al envío, clientes lentos agotarían el pool."""
    eventos = asyncio.run(orden_de_una_peticion(Conexion))

    assert eventos == ["pide conexión", "endpoint", "devuelve conexión", "empieza a enviar"]


def test_without_function_scope_the_connection_waits_for_the_response() -> None:
    """El comportamiento por defecto de FastAPI, que es el que se evita: devuelve la conexión después de enviar."""
    eventos = asyncio.run(orden_de_una_peticion(Annotated[AsyncConnection, Depends(get_connection)]))

    assert eventos == ["pide conexión", "endpoint", "empieza a enviar", "devuelve conexión"]


def test_repositories_use_the_connection_with_function_scope() -> None:
    """`Conexion` se define en repositories/__init__.py; los demás la usan en vez de `Depends(get_connection)`."""
    for path in (SRC / "repositories").glob("*.py"):
        if path.name == "__init__.py":
            continue
        assert "Depends(get_connection" not in path.read_text(), (
            f"{path.name}: usar `Conexion` de public_api.repositories"
        )
