"""SQL de transacciones: buscar la institución y consultar cpat.f_transacciones_api."""

from dataclasses import dataclass
from typing import Annotated, Any

import sqlalchemy as sa
from fastapi import Depends
from sqlalchemy.dialects.postgresql import aggregate_order_by
from sqlalchemy.ext.asyncio import AsyncConnection
from sqlalchemy.sql.elements import ColumnElement

from public_api.db.session import get_connection
from public_api.db.tables import (
    f_transacciones_api,
    instituciones,
    periodos,
    periodos_instituciones,
    procedimiento_administrativo,
    transacciones,
)
from public_api.repositories import DbRow
from public_api.repositories.comun import texto_igual
from public_api.repositories.paginacion import Posicion, keyset_condition, orden_keyset


@dataclass(frozen=True)
class LlamadaFuncion:
    """Los argumentos de cpat.f_transacciones_api. Usa el primero que venga: registro, institución o nivel."""

    anio: int
    nivel_institucion: str | None = None
    id_institucion: int | None = None
    id_registro: int | None = None
    codigo_registro: str | None = None


@dataclass(frozen=True)
class FiltrosTransacciones:
    """Filtros sobre el resultado de la función; None = sin ese filtro."""

    canal: str | None = None
    vigencia_canal: str | None = None
    id_estado_transaccion: int | None = None


@dataclass(frozen=True)
class ConsultaTransacciones:
    llamada: LlamadaFuncion
    filtros: FiltrosTransacciones


@dataclass(frozen=True)
class PedidoTransacciones:
    consulta: ConsultaTransacciones
    orden: str
    descendente: bool
    limite: int
    posicion: Posicion | None


def build_buscar_instituciones_query(codigo: str) -> sa.Select[Any]:
    i = instituciones.c
    return sa.select(i.id, i.codigo).where(texto_igual(i.codigo, codigo)).limit(2)


def columna_orden(t: sa.TableValuedAlias, orden: str) -> ColumnElement[Any]:
    columnas: dict[str, ColumnElement[Any]] = {
        "nombre_institucion": t.c.institucion["nombre"].astext,
        "nombre": t.c.nombre,
        "codigo": t.c.codigo,
        "canal": t.c.canal,
        "total": t.c.total,  # bigint: null (sin datos o sin información) va al final
    }
    return columnas[orden]


def condiciones(t: sa.TableValuedAlias, filtros: FiltrosTransacciones) -> list[ColumnElement[bool]]:
    """La función ya deja solo los registros validados por la autoridad."""
    cond: list[ColumnElement[bool]] = []
    if filtros.canal is not None:
        cond.append(t.c.canal == filtros.canal)
    if filtros.vigencia_canal is not None:
        cond.append(t.c.vigencia_canal == filtros.vigencia_canal)
    if filtros.id_estado_transaccion is not None:
        cond.append(sa.cast(t.c.estado_transaccion["id"].astext, sa.Integer) == filtros.id_estado_transaccion)
    return cond


def build_pagina_query(pedido: PedidoTransacciones) -> sa.Select[Any]:
    llamada = pedido.consulta.llamada
    t = f_transacciones_api(
        llamada.anio, llamada.nivel_institucion, llamada.id_institucion, llamada.id_registro, llamada.codigo_registro
    )
    columna = columna_orden(t, pedido.orden)
    desempate = [t.c.id, t.c.canal]
    query = (
        sa.select(
            *t.c,  # las columnas de la función ya tienen la forma de la respuesta
            columna.label("valor_orden"),
            # La función calcula el año completo igual: el total sale de la misma consulta.
            sa.func.count().over().label("total_filas"),
        )
        .where(*condiciones(t, pedido.consulta.filtros))
        .order_by(*orden_keyset(columna, pedido.descendente, desempate))
        .limit(pedido.limite)
    )
    if pedido.posicion is not None:
        query = query.where(keyset_condition(columna, pedido.descendente, desempate, pedido.posicion))
    return query


def periodo_vigente() -> ColumnElement[Any]:
    """El período que usa cpat.f_transacciones (la que envuelve la _api) para `validado_ctd`.

    El abierto o, si no hay, el último cerrado.
    """
    abierto = (
        sa.select(periodos.c.id)
        .where(periodos.c.fecha_inicio < sa.func.now(), periodos.c.fecha_fin > sa.func.now())
        .order_by(periodos.c.id.desc())
        .limit(1)
        .scalar_subquery()
    )
    ultimo_cerrado = (
        sa.select(periodos.c.id)
        .where(periodos.c.fecha_fin < sa.func.now())
        .order_by(periodos.c.id.desc())
        .limit(1)
        .scalar_subquery()
    )
    return sa.func.coalesce(abierto, ultimo_cerrado)


def build_validador_query(anio: int) -> sa.Select[Any]:
    """Valores baratos que cambian cuando cambia el resultado de la función para el año.

    `periodos_instituciones` no tiene fecha, y de su `estado` salen `validado_autoridad` (por el que se filtra) y
    `validado_ctd`: se resume con un md5. El `count(*)` del año detecta transacciones borradas.
    """
    pi = periodos_instituciones.c
    estado = sa.func.json_build_array(pi.periodo_id, pi.oae_id, pi.estado)
    estados = sa.func.json_agg(aggregate_order_by(estado, pi.periodo_id, pi.oae_id, pi.estado))
    del_anio = transacciones.c.anio == anio
    return sa.select(
        sa.select(sa.func.max(transacciones.c.fecha_actualizacion))
        .where(del_anio)
        .scalar_subquery()
        .label("transacciones"),
        sa.select(sa.func.count()).select_from(transacciones).where(del_anio).scalar_subquery().label("cantidad"),
        sa.select(sa.func.max(procedimiento_administrativo.c.fecha_actualizacion)).scalar_subquery().label("registros"),
        sa.select(sa.func.max(instituciones.c.fecha_actualizacion)).scalar_subquery().label("instituciones"),
        periodo_vigente().label("periodo"),
        sa.select(sa.func.md5(sa.func.coalesce(sa.cast(estados, sa.Text), ""))).scalar_subquery().label("estados"),
    )


class TransaccionesRepository:
    def __init__(self, connection: Annotated[AsyncConnection, Depends(get_connection)]) -> None:
        self.connection = connection

    async def buscar_instituciones(self, codigo: str) -> list[DbRow]:
        result = await self.connection.execute(build_buscar_instituciones_query(codigo))
        return list(result.mappings().all())

    async def pagina(self, pedido: PedidoTransacciones) -> list[DbRow]:
        result = await self.connection.execute(build_pagina_query(pedido))
        return list(result.mappings().all())

    async def validador(self, anio: int) -> DbRow:
        result = await self.connection.execute(build_validador_query(anio))
        fila: DbRow = result.mappings().one()
        return fila
