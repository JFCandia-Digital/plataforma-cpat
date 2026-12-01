"""SQL de transacciones: buscar la institución o el registro, y consultar cpat.f_transacciones."""

from dataclasses import dataclass
from typing import Annotated, Any

import sqlalchemy as sa
from fastapi import Depends
from sqlalchemy.dialects.postgresql import JSONB, aggregate_order_by
from sqlalchemy.ext.asyncio import AsyncConnection
from sqlalchemy.sql.elements import ColumnElement

from public_api.db.session import get_connection
from public_api.db.tables import (
    MESES,
    f_transacciones,
    instituciones,
    periodos,
    periodos_instituciones,
    procedimiento_administrativo,
    transacciones,
    v_registros,
)
from public_api.repositories import DbRow
from public_api.repositories.paginacion import Posicion, keyset_condition, orden_keyset
from public_api.repositories.registros import filtro_base, texto_igual

# Para buscar una institución, la función ignora `_tipo_institucion` (lo dice su comentario).
TIPO_NIVEL_CENTRAL = 0
TIPO_MUNICIPIOS = 1


@dataclass(frozen=True)
class LlamadaFuncion:
    """Los argumentos de cpat.f_transacciones. En nivel central y municipios, id_institucion va en 0 (no NULL)."""

    tipo_institucion: int
    id_institucion: int
    anio: int


@dataclass(frozen=True)
class FiltrosTransacciones:
    """Filtros sobre el resultado de la función; None = sin ese filtro."""

    id_registro: int | None = None
    nombre: str | None = None
    estado: str | None = None
    canal: str | None = None
    vigencia_canal: str | None = None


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


@dataclass(frozen=True)
class BusquedaInstitucion:
    """Todas las condiciones que vengan se combinan con AND."""

    codigo: str | None = None
    nombre: str | None = None
    codigo_del_registro: str | None = None


def build_buscar_registro_query(registro_id: int | None, codigo: str | None) -> sa.Select[Any]:
    """El registro publicable (mismo filtro base que /registros) y el código de su institución."""
    v = v_registros.c
    query = sa.select(v.id, v.institucion["codigo"].astext.label("codigo_institucion")).where(filtro_base())
    if registro_id is not None:
        query = query.where(v.id == registro_id)
    if codigo is not None:
        query = query.where(texto_igual(v.codigo, codigo))
    return query.limit(2)


def build_buscar_instituciones_query(busqueda: BusquedaInstitucion) -> sa.Select[Any]:
    i = instituciones.c
    query = sa.select(i.id, i.codigo)
    if busqueda.codigo is not None:
        query = query.where(texto_igual(i.codigo, busqueda.codigo))
    if busqueda.nombre is not None:
        query = query.where(texto_igual(i.descripcion, busqueda.nombre))
    if busqueda.codigo_del_registro is not None:
        query = query.where(i.codigo == busqueda.codigo_del_registro)
    return query.limit(2)


def columna_orden(t: sa.TableValuedAlias, orden: str) -> ColumnElement[Any]:
    if orden == "total":
        # `total` es texto: los números se ordenan como número y 'Sin información' queda como NULL (al final).
        return sa.case((t.c.total.regexp_match(r"^\d+$"), sa.cast(t.c.total, sa.BigInteger)))
    columnas = {
        "nombre_institucion": t.c.nombre_institucion,
        "nombre": t.c.nombre_registro,
        "codigo": t.c.codigo_registro,
        "canal": t.c.canal_transaccional,
    }
    return columnas[orden]


def columnas_publicadas(t: sa.TableValuedAlias) -> list[ColumnElement[Any]]:
    """Solo lo que se publica, con los nombres de /registros. Los campos ocultos no se seleccionan."""
    institucion = sa.func.jsonb_build_object(
        "codigo",
        t.c.codigo_institucion,
        "nombre",
        t.c.nombre_institucion,
        "nivel",
        t.c.nivel_institucion,
        "ministerio",
        t.c.ministerio,
        "codigo_ministerio",
        t.c.codigo_ministerio,
        type_=JSONB,
    )
    return [
        institucion.label("institucion"),
        t.c.estado_registro.label("estado"),
        t.c.id_registro.label("id"),
        t.c.codigo_registro.label("codigo"),
        t.c.nombre_registro.label("nombre"),
        t.c.vigencia_canal,
        t.c.canal_transaccional.label("canal"),
        *(t.c[mes] for mes in MESES),
        t.c.total,
        t.c.estado_transaccion,
    ]


def condiciones(t: sa.TableValuedAlias, filtros: FiltrosTransacciones) -> list[ColumnElement[bool]]:
    cond = [t.c.validado_autoridad == "Sí"]  # siempre: solo registros validados por la autoridad
    if filtros.id_registro is not None:
        cond.append(t.c.id_registro == filtros.id_registro)
    if filtros.nombre is not None:
        cond.append(texto_igual(t.c.nombre_registro, filtros.nombre))
    if filtros.estado is not None:
        cond.append(texto_igual(t.c.estado_registro, filtros.estado))
    if filtros.canal is not None:
        cond.append(texto_igual(t.c.canal_transaccional, filtros.canal))
    if filtros.vigencia_canal is not None:
        cond.append(t.c.vigencia_canal == filtros.vigencia_canal)
    return cond


def build_pagina_query(pedido: PedidoTransacciones) -> sa.Select[Any]:
    llamada = pedido.consulta.llamada
    t = f_transacciones(llamada.tipo_institucion, llamada.id_institucion, llamada.anio)
    columna = columna_orden(t, pedido.orden)
    desempate = [t.c.id_registro, t.c.canal_transaccional]
    query = (
        sa.select(
            *columnas_publicadas(t),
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
    """El mismo período que usa cpat.f_transacciones para `validado_ctd`: el abierto o, si no hay, el último cerrado."""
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

    async def buscar_registro(self, registro_id: int | None, codigo: str | None) -> DbRow | None:
        result = await self.connection.execute(build_buscar_registro_query(registro_id, codigo))
        fila: DbRow | None = result.mappings().first()
        return fila

    async def buscar_instituciones(self, busqueda: BusquedaInstitucion) -> list[DbRow]:
        result = await self.connection.execute(build_buscar_instituciones_query(busqueda))
        return list(result.mappings().all())

    async def pagina(self, pedido: PedidoTransacciones) -> list[DbRow]:
        result = await self.connection.execute(build_pagina_query(pedido))
        return list(result.mappings().all())

    async def validador(self, anio: int) -> DbRow:
        result = await self.connection.execute(build_validador_query(anio))
        fila: DbRow = result.mappings().one()
        return fila
