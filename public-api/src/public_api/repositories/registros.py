"""SQL de registros sobre la vista cpat.v_registros."""

from dataclasses import dataclass
from typing import Annotated, Any

import sqlalchemy as sa
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncConnection
from sqlalchemy.sql.elements import ColumnElement

from public_api.db.session import get_connection
from public_api.db.tables import instituciones, v_registros
from public_api.repositories import DbRow
from public_api.repositories.paginacion import Posicion, keyset_condition, orden_keyset

v = v_registros.c

# Las 11 respuestas del formulario que son filtro de /registros: las preguntas con busqueda_api = true
# desde la 0162 (llave_api → id_pregunta). No aplica filtros; la usa el test de deriva de la fase 4.
FILTROS_RESPUESTAS = {
    "requiere_otras_fuentes": 11,
    "pago_asociado": 15,
    "tipo_usuario": 18,
    "nivel_digitalizacion": 23,
    "tipo_expediente": 28,
    "interesados_acceden_expediente": 29,
    "firma_electronica": 34,
    "practica_notificaciones": 35,
    "requiere_documentos": 42,
    "medio_comunicaciones_oficiales": 101,
    "ingreso_solicitudes": 107,
}

COLUMNAS_ORDEN: dict[str, ColumnElement[Any]] = {
    "codigo": v.codigo,
    "id": v.id,
    "nombre": v.nombre,
    "nombre_institucion": v.institucion["nombre"].astext,
    "fecha_creacion": v.fecha_creacion,
    "fecha_actualizacion": v.fecha_actualizacion,
}

# Todas las columnas de la vista menos validado_autoridad (siempre 'Sí').
COLUMNAS_RESPUESTA = [columna for columna in v if columna.name != "validado_autoridad"]


@dataclass(frozen=True)
class FiltrosRegistros:
    """Cada campo en None significa "sin ese filtro"."""

    id: int | None = None
    codigo: str | None = None
    nombre: str | None = None
    tipo_id: str | None = None
    tipo_descripcion: str | None = None
    estado: str | None = None
    vigencia: str | None = None
    usa_notificador_estado: str | None = None
    requiere_otras_fuentes: str | None = None
    pago_asociado: str | None = None
    tipo_usuario: str | None = None
    nivel_digitalizacion: str | None = None
    tipo_expediente: str | None = None
    interesados_acceden_expediente: str | None = None
    firma_electronica: str | None = None
    practica_notificaciones: str | None = None
    requiere_documentos: str | None = None
    medio_comunicaciones_oficiales: str | None = None
    ingreso_solicitudes: str | None = None
    codigo_institucion: str | None = None


@dataclass(frozen=True)
class PedidoPagina:
    filtros: FiltrosRegistros
    orden: str
    descendente: bool
    limite: int
    posicion: Posicion | None


def filtro_base() -> ColumnElement[bool]:
    # La vista ya lo aplica; se repite por si alguien la regenera sin él.
    return sa.and_(v.validado_autoridad == "Sí", v.codigo.is_not(None))


def texto_igual(columna: ColumnElement[Any], valor: str) -> ColumnElement[bool]:
    """Igualdad exacta sin distinguir mayúsculas ni espacios en los extremos."""
    return sa.func.lower(sa.func.trim(columna)) == sa.func.lower(sa.func.trim(valor))


def condiciones(filtros: FiltrosRegistros) -> list[ColumnElement[bool]]:
    """El filtro base más un `if` por cada filtro que vino."""
    cond = [filtro_base()]
    if filtros.codigo_institucion is not None:
        cond.append(texto_igual(v.institucion["codigo"].astext, filtros.codigo_institucion))
    # Datos del registro
    if filtros.id is not None:
        cond.append(v.id == filtros.id)
    if filtros.codigo is not None:
        cond.append(texto_igual(v.codigo, filtros.codigo))
    if filtros.nombre is not None:
        cond.append(texto_igual(v.nombre, filtros.nombre))
    if filtros.tipo_id is not None:
        cond.append(v.tipo_procedimiento["id"].astext == filtros.tipo_id)
    if filtros.tipo_descripcion is not None:
        cond.append(v.tipo_procedimiento["descripcion"].astext == filtros.tipo_descripcion)
    if filtros.estado is not None:
        cond.append(texto_igual(v.estado, filtros.estado))
    if filtros.vigencia is not None:
        cond.append(v.vigencia == filtros.vigencia)
    if filtros.usa_notificador_estado is not None:
        cond.append(texto_igual(v.usa_notificador_estado, filtros.usa_notificador_estado))
    # Respuestas del formulario (FILTROS_RESPUESTAS)
    if filtros.requiere_otras_fuentes is not None:
        cond.append(texto_igual(v.requiere_otras_fuentes, filtros.requiere_otras_fuentes))
    if filtros.pago_asociado is not None:
        cond.append(texto_igual(v.pago_asociado, filtros.pago_asociado))
    if filtros.tipo_usuario is not None:
        cond.append(texto_igual(v.tipo_usuario, filtros.tipo_usuario))
    if filtros.nivel_digitalizacion is not None:
        cond.append(texto_igual(v.nivel_digitalizacion, filtros.nivel_digitalizacion))
    if filtros.tipo_expediente is not None:
        cond.append(texto_igual(v.tipo_expediente, filtros.tipo_expediente))
    if filtros.interesados_acceden_expediente is not None:
        cond.append(texto_igual(v.interesados_acceden_expediente, filtros.interesados_acceden_expediente))
    if filtros.firma_electronica is not None:
        cond.append(texto_igual(v.firma_electronica, filtros.firma_electronica))
    if filtros.practica_notificaciones is not None:
        cond.append(texto_igual(v.practica_notificaciones, filtros.practica_notificaciones))
    if filtros.requiere_documentos is not None:
        cond.append(texto_igual(v.requiere_documentos, filtros.requiere_documentos))
    if filtros.medio_comunicaciones_oficiales is not None:
        cond.append(texto_igual(v.medio_comunicaciones_oficiales, filtros.medio_comunicaciones_oficiales))
    if filtros.ingreso_solicitudes is not None:
        cond.append(texto_igual(v.ingreso_solicitudes, filtros.ingreso_solicitudes))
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
    # Consulta aparte y no count(*) OVER (): esa obliga a calcular las respuestas de todas las filas.
    return sa.select(sa.func.count()).select_from(v_registros).where(*condiciones(filtros))


def build_registro_query(registro_id: int) -> sa.Select[Any]:
    return sa.select(*COLUMNAS_RESPUESTA).where(filtro_base(), v.id == registro_id)


def build_validador_listado_query() -> sa.Select[Any]:
    """Global, sin los filtros del cliente: con filtros sobre respuestas costaría ~1,5 s en cada página.

    La fecha detecta registros editados; el `count(*)`, los que dejan de publicarse (eso no mueve ninguna fecha).
    `fecha_actualizacion` es texto en la vista (`YYYY-MM-DD HH:MM:SS`): `max` compara bien y luego se convierte.
    """
    return sa.select(
        sa.cast(sa.func.max(v.fecha_actualizacion), sa.DateTime).label("fecha"),
        sa.func.count().label("cantidad"),
        sa.select(sa.func.max(instituciones.c.updated_at)).scalar_subquery().label("instituciones"),
    ).where(filtro_base())


def build_validador_registro_query(registro_id: int) -> sa.Select[Any]:
    """La fecha del registro y la de su institución (el nombre de la institución sale en la respuesta)."""
    return (
        sa.select(
            sa.cast(v.fecha_actualizacion, sa.DateTime).label("fecha"),
            instituciones.c.updated_at.label("institucion"),
        )
        .select_from(v_registros.outerjoin(instituciones, instituciones.c.codigo == v.institucion["codigo"].astext))
        .where(filtro_base(), v.id == registro_id)
    )


class RegistrosRepository:
    def __init__(self, connection: Annotated[AsyncConnection, Depends(get_connection)]) -> None:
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
