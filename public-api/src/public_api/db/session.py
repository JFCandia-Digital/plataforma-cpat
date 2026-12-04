"""Conexión a la base: engine, sesión de solo lectura y una conexión por petición."""

from collections.abc import AsyncIterator
from typing import Any

from fastapi import Request
from sqlalchemy import URL, event
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

from public_api.core.config import Settings


def build_url(settings: Settings) -> URL:
    # Sin `options` en la URL: RDS Proxy rechaza ese parámetro de arranque.
    query = {"target_session_attrs": settings.db_target_session_attrs} if settings.db_target_session_attrs else {}
    return URL.create(
        "postgresql+psycopg",
        username=settings.db_user,
        password=settings.db_pass.get_secret_value(),
        host=settings.db_host,
        port=settings.db_port,
        database=settings.db_database,
        query=query,
    )


def session_statements(settings: Settings) -> list[str]:
    """Los SET que deja cada conexión nueva: esquema, solo lectura, tope por consulta, fechas y nombre."""
    return [
        "SET search_path TO cpat",
        "SET default_transaction_read_only TO on",
        f"SET statement_timeout TO {settings.db_statement_timeout_ms:d}",
        "SET DateStyle TO 'ISO, YMD'",
        "SET application_name TO 'cpat-public-api'",
    ]


def build_engine(settings: Settings) -> AsyncEngine:
    engine = create_async_engine(
        build_url(settings),
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_timeout=settings.db_pool_timeout_s,
        pool_pre_ping=True,
        pool_recycle=1800,
        # RDS Proxy no reparte prepared statements entre conexiones: psycopg no debe prepararlos.
        connect_args={"prepare_threshold": None},
    )
    statements = session_statements(settings)

    @event.listens_for(engine.sync_engine, "connect")
    def apply_session_statements(dbapi_connection: Any, _record: Any) -> None:
        # Con autocommit, los SET quedan fijos en la conexión; dentro de una transacción
        # se perderían con el rollback que hace el pool al devolverla.
        dbapi_connection.autocommit = True
        cursor = dbapi_connection.cursor()
        for statement in statements:
            cursor.execute(statement)
        cursor.close()
        dbapi_connection.autocommit = False

    return engine


async def get_connection(request: Request) -> AsyncIterator[AsyncConnection]:
    """Una conexión del pool por petición; vuelve al pool al terminar."""
    engine: AsyncEngine = request.app.state.engine
    async with engine.connect() as connection:
        yield connection
