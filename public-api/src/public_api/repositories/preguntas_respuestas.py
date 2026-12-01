"""SQL de preguntas y respuestas: una sola consulta trae las preguntas con sus alternativas."""

from dataclasses import dataclass
from typing import Annotated

import sqlalchemy as sa
from fastapi import Depends
from sqlalchemy.dialects.postgresql import aggregate_order_by
from sqlalchemy.ext.asyncio import AsyncConnection

from public_api.db.session import get_connection
from public_api.db.tables import alternativas, preguntas
from public_api.repositories import DbRow

COLUMNAS_ORDEN = {
    "secuencia": preguntas.c.secuencia,
    "id_pregunta": preguntas.c.id_pregunta,
    "llave_api": preguntas.c.llave_api,
    "seccion": preguntas.c.seccion,
}


@dataclass(frozen=True)
class FiltrosPreguntas:
    """Lo que el service pide; cada campo en None significa "sin ese filtro"."""

    orden: str
    descendente: bool
    id_pregunta: int | None = None
    llave_api: str | None = None
    seccion: str | None = None
    busqueda_api: bool | None = None
    aplicaciones: list[str] | None = None
    q: str | None = None


def escape_like(texto: str) -> str:
    """Para que `%` y `_` escritos por el cliente se busquen tal cual en ILIKE."""
    return texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def alternativas_de_cada_pregunta() -> sa.ScalarSelect[object]:
    """Subconsulta que arma las alternativas de la pregunta de la fila como un arreglo JSON."""
    alternativa = sa.func.json_build_object(
        "id_pregunta",
        alternativas.c.id_pregunta,
        "id_alternativa",
        alternativas.c.id_alternativa,
        "alternativa",
        alternativas.c.labels,
        "descripcion",
        alternativas.c.descripcion_api,
    )
    en_orden = aggregate_order_by(
        alternativa, alternativas.c.orden_alternativa.asc().nulls_last(), alternativas.c.id_alternativa
    )
    return (
        # Sin alternativas, json_agg da NULL: `json_build_array()` sin argumentos es el arreglo vacío. (Un
        # `cast("[]", JSON)` no sirve: SQLAlchemy serializa el parámetro y llega el texto "[]", no un arreglo.)
        sa.select(sa.func.coalesce(sa.func.json_agg(en_orden), sa.func.json_build_array()))
        .where(alternativas.c.id_pregunta == preguntas.c.id_pregunta)
        .scalar_subquery()
    )


def build_preguntas_query(filtros: FiltrosPreguntas) -> sa.Select[tuple[object, ...]]:
    query = sa.select(
        preguntas.c.id_pregunta,
        preguntas.c.pregunta,
        preguntas.c.seccion,
        preguntas.c.llave_api,
        preguntas.c.descripcion_api,
        preguntas.c.busqueda_api,
        preguntas.c.aplicacion,
        alternativas_de_cada_pregunta().label("alternativas"),
    ).where(preguntas.c.llave_api.is_not(None))  # solo las preguntas que son campos de la API

    if filtros.id_pregunta is not None:
        query = query.where(preguntas.c.id_pregunta == filtros.id_pregunta)
    if filtros.llave_api is not None:
        query = query.where(preguntas.c.llave_api == filtros.llave_api)
    if filtros.seccion is not None:
        query = query.where(preguntas.c.seccion == filtros.seccion)
    if filtros.busqueda_api is not None:
        query = query.where(preguntas.c.busqueda_api == filtros.busqueda_api)
    if filtros.aplicaciones is not None:
        aplicacion_normalizada = sa.func.coalesce(sa.func.lower(sa.func.trim(preguntas.c.aplicacion)), "")
        query = query.where(aplicacion_normalizada.in_(filtros.aplicaciones))
    if filtros.q is not None:
        query = query.where(preguntas.c.pregunta.ilike(f"%{escape_like(filtros.q)}%", escape="\\"))

    columna = COLUMNAS_ORDEN[filtros.orden]
    orden = columna.desc() if filtros.descendente else columna.asc()
    return query.order_by(orden.nulls_last(), preguntas.c.id_pregunta)


def build_validador_query() -> sa.Select[tuple[object, ...]]:
    """md5 de lo publicado (preguntas con sus alternativas) y la fecha más reciente de las preguntas.

    La fecha sola no basta: hay migraciones que cambiaron textos sin tocarla. `json_build_array` respeta la
    posición de los NULL, así dos filas distintas no dan el mismo texto.
    """
    alternativa = sa.func.json_build_array(
        alternativas.c.id_alternativa,
        alternativas.c.labels,
        alternativas.c.descripcion_api,
        alternativas.c.orden_alternativa,
    )
    alternativas_json = (
        sa.select(sa.func.json_agg(aggregate_order_by(alternativa, alternativas.c.id_alternativa)))
        .where(alternativas.c.id_pregunta == preguntas.c.id_pregunta)
        .scalar_subquery()
    )
    pregunta = sa.func.json_build_array(
        preguntas.c.id_pregunta,
        preguntas.c.pregunta,
        preguntas.c.seccion,
        preguntas.c.aplicacion,
        preguntas.c.llave_api,
        preguntas.c.descripcion_api,
        preguntas.c.busqueda_api,
        preguntas.c.secuencia,
        alternativas_json,
    )
    todo = sa.func.json_agg(aggregate_order_by(pregunta, preguntas.c.id_pregunta))
    return sa.select(
        sa.func.md5(sa.func.coalesce(sa.cast(todo, sa.Text), "")).label("huella"),
        sa.func.max(preguntas.c.fecha_actualizacion).label("fecha"),
    ).where(preguntas.c.llave_api.is_not(None))


class PreguntasRespuestasRepository:
    def __init__(self, connection: Annotated[AsyncConnection, Depends(get_connection)]) -> None:
        self.connection = connection

    async def listar(self, filtros: FiltrosPreguntas) -> list[DbRow]:
        result = await self.connection.execute(build_preguntas_query(filtros))
        return list(result.mappings().all())

    async def validador(self) -> DbRow:
        result = await self.connection.execute(build_validador_query())
        return result.mappings().one()
