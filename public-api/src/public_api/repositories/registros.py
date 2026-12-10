"""SQL de registros sobre la vista cpat.v_registros."""

from dataclasses import dataclass
from typing import Any

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import aggregate_order_by
from sqlalchemy.sql.elements import ColumnElement

from public_api.db.tables import alternativas, instituciones, preguntas, respuestas, v_registros
from public_api.repositories import Conexion, DbRow
from public_api.repositories.comun import texto_igual
from public_api.repositories.paginacion import Posicion, keyset_condition, orden_keyset

v = v_registros.c

COLUMNAS_ORDEN: dict[str, ColumnElement[Any]] = {
    "codigo": v.codigo,
    "id": v.id,
    "nombre_institucion": v.institucion["nombre"].astext,
    "fecha_creacion": v.fecha_creacion,
    "fecha_actualizacion": v.fecha_actualizacion,
}

# La vista solo trae lo publicable: se publican todas sus columnas.
COLUMNAS_RESPUESTA = list(v)


@dataclass(frozen=True)
class FiltrosRegistros:
    """Cada campo en None significa "sin ese filtro".

    `preguntas` e `id_alternativa` filtran por las respuestas: el registro tiene que haber respondido alguna de esas
    preguntas (con esa alternativa, si viene).
    """

    id: int | None = None
    codigo: str | None = None
    tipo_id: str | None = None
    id_institucion: int | None = None
    codigo_institucion: str | None = None
    preguntas: tuple[int, ...] | None = None
    id_alternativa: int | None = None


@dataclass(frozen=True)
class PedidoPagina:
    filtros: FiltrosRegistros
    orden: str
    descendente: bool
    limite: int
    posicion: Posicion | None


def condiciones(filtros: FiltrosRegistros) -> list[ColumnElement[bool]]:
    """Un `if` por cada filtro que vino."""
    cond: list[ColumnElement[bool]] = []
    # Datos del registro
    if filtros.id is not None:
        cond.append(v.id == filtros.id)
    if filtros.codigo is not None:
        cond.append(texto_igual(v.codigo, filtros.codigo))
    if filtros.tipo_id is not None:
        cond.append(v.tipo_procedimiento["id"].astext == filtros.tipo_id)
    # Institución
    if filtros.id_institucion is not None:
        cond.append(sa.cast(v.institucion["id"].astext, sa.Integer) == filtros.id_institucion)
    if filtros.codigo_institucion is not None:
        cond.append(texto_igual(v.institucion["codigo"].astext, filtros.codigo_institucion))
    # Respuestas del formulario: en cpat.respuestas (filtrar el json de `nomina` es mucho más lento)
    if filtros.preguntas is not None:
        respondieron = sa.select(respuestas.c.id_procedimiento).where(respuestas.c.id_pregunta.in_(filtros.preguntas))
        if filtros.id_alternativa is not None:
            respondieron = respondieron.where(respuestas.c.id_alternativa == filtros.id_alternativa)
        cond.append(v.id.in_(respondieron))
    return cond


def build_pagina_query(pedido: PedidoPagina) -> sa.Select[Any]:
    columna = COLUMNAS_ORDEN[pedido.orden]
    query = (
        # valor_orden viaja en el cursor; no es parte de la respuesta.
        sa.select(*COLUMNAS_RESPUESTA, columna.label("valor_orden"))
        .where(*condiciones(pedido.filtros))
        .order_by(*orden_keyset(columna, pedido.descendente, [v.id]))
        .limit(pedido.limite)
    )
    if pedido.posicion is not None:
        query = query.where(keyset_condition(columna, pedido.descendente, [v.id], pedido.posicion))
    return query


def build_total_query(filtros: FiltrosRegistros) -> sa.Select[Any]:
    # Consulta aparte y no count(*) OVER (): esa obliga a calcular `nomina` de todas las filas.
    return sa.select(sa.func.count()).select_from(v_registros).where(*condiciones(filtros))


def build_registro_query(registro_id: int) -> sa.Select[Any]:
    return sa.select(*COLUMNAS_RESPUESTA).where(v.id == registro_id)


def huella_textos_formulario() -> ColumnElement[Any]:
    """md5 de lo que `nomina` toma del catálogo: el texto y el orden de las preguntas, y el de las alternativas.

    `tipo_respuesta_render` decide si una respuesta sale como texto libre o como alternativa. Ninguna de estas
    columnas mueve la fecha de un registro, y hay migraciones que corrigen textos sin tocar ninguna fecha.
    """
    pregunta = sa.func.json_build_array(
        preguntas.c.id_pregunta, preguntas.c.pregunta, preguntas.c.secuencia, preguntas.c.tipo_respuesta_render
    )
    alternativa = sa.func.json_build_array(
        alternativas.c.id_alternativa, alternativas.c.labels, alternativas.c.orden_alternativa
    )
    todo = sa.func.json_build_array(
        sa.select(sa.func.json_agg(aggregate_order_by(pregunta, preguntas.c.id_pregunta))).scalar_subquery(),
        sa.select(sa.func.json_agg(aggregate_order_by(alternativa, alternativas.c.id_alternativa))).scalar_subquery(),
    )
    return sa.func.md5(sa.cast(todo, sa.Text))


def build_validador_listado_query() -> sa.Select[Any]:
    """Global, sin los filtros del cliente: con filtros sobre respuestas costaría bastante más en cada página.

    La fecha detecta registros editados; el `count(*)`, los que dejan de publicarse (eso no mueve ninguna fecha); la
    huella, los textos del formulario. `fecha_actualizacion` es texto ISO 8601 con offset: el cast a `timestamp`
    descarta el offset y queda la hora de Chile, como la guarda la base.
    """
    return sa.select(
        sa.cast(sa.func.max(v.fecha_actualizacion), sa.DateTime).label("fecha"),
        sa.func.count().label("cantidad"),
        sa.select(sa.func.max(instituciones.c.updated_at)).scalar_subquery().label("instituciones"),
        huella_textos_formulario().label("textos"),
    )


def build_validador_registro_query(registro_id: int) -> sa.Select[Any]:
    """La fecha del registro, la de su institución (su nombre sale en la respuesta) y la huella de los textos."""
    return (
        sa.select(
            sa.cast(v.fecha_actualizacion, sa.DateTime).label("fecha"),
            instituciones.c.updated_at.label("institucion"),
            huella_textos_formulario().label("textos"),
        )
        .select_from(v_registros.outerjoin(instituciones, instituciones.c.codigo == v.institucion["codigo"].astext))
        .where(v.id == registro_id)
    )


class RegistrosRepository:
    def __init__(self, connection: Conexion) -> None:
        self.connection = connection

    async def pagina(self, pedido: PedidoPagina) -> list[DbRow]:
        result = await self.connection.execute(build_pagina_query(pedido))
        return list(result.mappings().all())

    async def total(self, filtros: FiltrosRegistros) -> int:
        result = await self.connection.execute(build_total_query(filtros))
        return int(result.scalar_one())

    async def obtener(self, registro_id: int) -> DbRow | None:
        result = await self.connection.execute(build_registro_query(registro_id))
        fila: DbRow | None = result.mappings().one_or_none()
        return fila

    async def validador_listado(self) -> DbRow:
        result = await self.connection.execute(build_validador_listado_query())
        fila: DbRow = result.mappings().one()
        return fila

    async def validador_registro(self, registro_id: int) -> DbRow | None:
        result = await self.connection.execute(build_validador_registro_query(registro_id))
        fila: DbRow | None = result.mappings().one_or_none()
        return fila
