"""El rol de docs/base_de_datos.md: lee lo que la API necesita y nada más, y la sesión de la API es de solo lectura.

Se compara el **tipo** de error, no el mensaje: el texto depende del idioma del servidor.
"""

import asyncio
from collections.abc import Iterator
from typing import Any

import psycopg
import pytest
import sqlalchemy as sa
from psycopg import errors

from public_api.db.session import build_engine
from tests.integration.conftest import CLAVE_ROL, ROL, settings_api


@pytest.fixture
def conexion_rol(base: dict[str, Any]) -> Iterator[psycopg.Connection[Any]]:
    """Conexión directa como el rol, sin los SET de la API (los valores por defecto los pone el ALTER ROLE)."""
    with psycopg.connect(**{**base, "user": ROL, "password": CLAVE_ROL}, autocommit=True) as conn:
        yield conn


@pytest.mark.parametrize(
    "consulta",
    [
        "SELECT * FROM cpat.v_registros",
        "SELECT id_pregunta, pregunta, seccion, aplicacion, llave_api, descripcion_api, busqueda_api, secuencia, "
        "fecha_actualizacion FROM cpat.preguntas",
        "SELECT id_pregunta, id_alternativa, labels, descripcion_api, orden_alternativa FROM cpat.alternativas",
        "SELECT * FROM cpat.f_transacciones_api(2025, 'nivel_central', NULL, NULL, NULL)",
        "SELECT id_procedimiento FROM cpat.respuestas WHERE id_pregunta = 42",
        "SELECT max(updated_at) FROM cpat.instituciones",
        "SELECT id, codigo, descripcion, tipo, vigente, sigla, ministerio_seguimiento, fecha_actualizacion "
        "FROM cpat.instituciones",
        "SELECT count(*) FROM cpat.periodos_instituciones",
    ],
)
def test_role_reads_what_the_api_uses(conexion_rol: psycopg.Connection[Any], consulta: str) -> None:
    conexion_rol.execute(consulta).fetchall()  # type: ignore[arg-type]


@pytest.mark.parametrize("consulta", ["SELECT * FROM cpat.usuarios", "SELECT formulario_interno FROM cpat.preguntas"])
def test_role_cannot_read_the_rest(conexion_rol: psycopg.Connection[Any], consulta: str) -> None:
    with pytest.raises(errors.InsufficientPrivilege):
        conexion_rol.execute(consulta)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "consulta",
    [
        "INSERT INTO cpat.v_registros (id) VALUES (1)",
        "UPDATE cpat.preguntas SET pregunta = 'x'",
        "DELETE FROM cpat.instituciones",
    ],
)
def test_role_cannot_write(conexion_rol: psycopg.Connection[Any], consulta: str) -> None:
    # Se apaga el solo lectura de la sesión para ver que, además, el rol no tiene el permiso.
    conexion_rol.execute("SET default_transaction_read_only TO off")
    with pytest.raises(errors.InsufficientPrivilege):
        conexion_rol.execute(consulta)  # type: ignore[arg-type]


def test_role_defaults_to_read_only(conexion_rol: psycopg.Connection[Any]) -> None:
    fila = conexion_rol.execute("SHOW default_transaction_read_only").fetchone()

    assert fila == ("on",)


def test_api_session_rejects_insert_even_with_write_permission(base: dict[str, Any]) -> None:
    """Con el usuario administrador (que sí puede escribir), la sesión que arma la API igual es de solo lectura."""

    async def intentar() -> tuple[str, BaseException]:
        engine = build_engine(settings_api(base, db_user=base["user"], db_pass=base["password"]))
        try:
            async with engine.connect() as conn:
                read_only = (await conn.execute(sa.text("SHOW default_transaction_read_only"))).scalar_one()
                try:
                    await conn.execute(sa.text("INSERT INTO cpat.usuarios (id) VALUES (99)"))
                except sa.exc.DBAPIError as exc:
                    return read_only, exc
                raise AssertionError("el INSERT no falló")
        finally:
            await engine.dispose()

    read_only, error = asyncio.run(intentar())

    assert read_only == "on"
    assert isinstance(error, sa.exc.DBAPIError)
    assert isinstance(error.orig, errors.ReadOnlySqlTransaction)
