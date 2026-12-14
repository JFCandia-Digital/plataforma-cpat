"""SQL de instituciones sobre cpat.instituciones.

Se publican las validadas por la autoridad (algún período en estado 4), la misma condición con que cpat.v_registros
(0166) y cpat.f_transacciones_api (0173) dejan los registros. `nivel` y el ministerio se calculan como en la 0166,
para que una institución salga igual aquí y en `institucion` de los registros (el test de deriva lo compara).
"""

from dataclasses import dataclass
from typing import Any

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import aggregate_order_by
from sqlalchemy.sql.elements import ColumnElement

from public_api.db.tables import instituciones, periodos_instituciones
from public_api.repositories import Conexion, DbRow
from public_api.repositories.comun import texto_igual
from public_api.repositories.paginacion import Posicion, keyset_condition, orden_keyset

ESTADO_VALIDADO_POR_AUTORIDAD = 4

institucion = instituciones.alias("i")
ministerio = instituciones.alias("m")


def build_publicables() -> sa.Subquery:
    """Una fila por institución publicable, con las columnas ya calculadas (se filtra y ordena sobre ellas)."""
    i = institucion.c
    nivel = sa.case(
        (sa.func.lower(i.tipo).in_(["mun", "municipalidad"]), "municipalidad"),
        else_="nivel_central",
    )
    # Como la 0166: `ministerio_seguimiento` es texto y a veces no es un id ("sin dato").
    id_ministerio = sa.case(
        (i.ministerio_seguimiento.regexp_match("^[0-9]+$"), sa.cast(i.ministerio_seguimiento, sa.Integer))
    )
    validada = (
        sa.exists()
        .where(periodos_instituciones.c.oae_id == i.id)
        .where(periodos_instituciones.c.estado == ESTADO_VALIDADO_POR_AUTORIDAD)
    )
    return (
        sa.select(
            i.id,
            i.codigo,
            i.descripcion.label("nombre"),
            # La base guarda "" cuando no hay sigla.
            sa.func.nullif(sa.func.trim(i.sigla), "").label("sigla"),
            nivel.label("nivel"),
            ministerio.c.codigo.label("codigo_ministerio"),
            ministerio.c.descripcion.label("ministerio"),
            sa.case((i.vigente.is_(True), "vigente"), else_="no_vigente").label("vigencia"),
            # Solo para Last-Modified; no se publica.
            sa.func.greatest(i.fecha_actualizacion, i.updated_at).label("fecha"),
        )
        .select_from(institucion.outerjoin(ministerio, ministerio.c.id == id_ministerio))
        .where(validada)
        .subquery("publicables")
    )


publicables = build_publicables()
p = publicables.c

COLUMNAS_RESPUESTA = [p.id, p.codigo, p.nombre, p.sigla, p.nivel, p.codigo_ministerio, p.ministerio, p.vigencia]

COLUMNAS_ORDEN: dict[str, ColumnElement[Any]] = {
    "codigo": p.codigo,
    "id": p.id,
    "nombre": p.nombre,
}


@dataclass(frozen=True)
class FiltrosInstituciones:
    """Cada campo en None significa "sin ese filtro"."""

    codigo: str | None = None
    nivel: str | None = None
    vigencia: str | None = None
    codigo_ministerio: str | None = None


@dataclass(frozen=True)
class PedidoPagina:
    filtros: FiltrosInstituciones
    orden: str
    descendente: bool
    limite: int
    posicion: Posicion | None


def condiciones(filtros: FiltrosInstituciones) -> list[ColumnElement[bool]]:
    cond: list[ColumnElement[bool]] = []
    if filtros.codigo is not None:
        cond.append(texto_igual(p.codigo, filtros.codigo))
    if filtros.nivel is not None:
        cond.append(p.nivel == filtros.nivel)
    if filtros.vigencia is not None:
        cond.append(p.vigencia == filtros.vigencia)
    if filtros.codigo_ministerio is not None:
        cond.append(texto_igual(p.codigo_ministerio, filtros.codigo_ministerio))
    return cond


def build_pagina_query(pedido: PedidoPagina) -> sa.Select[Any]:
    columna = COLUMNAS_ORDEN[pedido.orden]
    query = (
        # valor_orden viaja en el cursor; no es parte de la respuesta.
        sa.select(*COLUMNAS_RESPUESTA, columna.label("valor_orden"))
        .where(*condiciones(pedido.filtros))
        .order_by(*orden_keyset(columna, pedido.descendente, [p.id]))
        .limit(pedido.limite)
    )
    if pedido.posicion is not None:
        query = query.where(keyset_condition(columna, pedido.descendente, [p.id], pedido.posicion))
    return query


def build_total_query(filtros: FiltrosInstituciones) -> sa.Select[Any]:
    return sa.select(sa.func.count()).select_from(publicables).where(*condiciones(filtros))


def build_institucion_query(id_institucion: int) -> sa.Select[Any]:
    return sa.select(*COLUMNAS_RESPUESTA).where(p.id == id_institucion)


def build_validador_query(id_institucion: int | None = None) -> sa.Select[Any]:
    """md5 de lo publicado y la fecha más reciente; de todas, o de una sola si viene `id_institucion`.

    La fecha sola no basta: que una institución quede validada (un período que pasa a estado 4) no mueve ninguna
    fecha. `json_build_array` respeta la posición de los NULL, así dos filas distintas no dan el mismo texto.
    """
    fila = sa.func.json_build_array(*COLUMNAS_RESPUESTA)
    todo = sa.func.json_agg(aggregate_order_by(fila, p.id))
    query = sa.select(
        sa.func.md5(sa.func.coalesce(sa.cast(todo, sa.Text), "")).label("huella"),
        sa.func.max(p.fecha).label("fecha"),
        sa.func.count().label("cantidad"),
    )
    if id_institucion is not None:
        query = query.where(p.id == id_institucion)
    return query


class InstitucionesRepository:
    def __init__(self, connection: Conexion) -> None:
        self.connection = connection

    async def pagina(self, pedido: PedidoPagina) -> list[DbRow]:
        result = await self.connection.execute(build_pagina_query(pedido))
        return list(result.mappings().all())

    async def total(self, filtros: FiltrosInstituciones) -> int:
        result = await self.connection.execute(build_total_query(filtros))
        return int(result.scalar_one())

    async def obtener(self, id_institucion: int) -> DbRow | None:
        result = await self.connection.execute(build_institucion_query(id_institucion))
        fila: DbRow | None = result.mappings().one_or_none()
        return fila

    async def validador(self, id_institucion: int | None = None) -> DbRow:
        """Siempre una fila. Con `id_institucion`, `cantidad` es 0 si no existe o no se publica."""
        result = await self.connection.execute(build_validador_query(id_institucion))
        fila: DbRow = result.mappings().one()
        return fila
