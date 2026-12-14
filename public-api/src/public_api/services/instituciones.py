"""Reglas de instituciones: filtros, cursor y total solo en la primera página."""

from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import Depends

from public_api.core.config import Settings, get_settings
from public_api.core.errors import NotFound
from public_api.repositories.instituciones import FiltrosInstituciones, InstitucionesRepository, PedidoPagina
from public_api.schemas.common import CursorMeta, parse_sort
from public_api.schemas.instituciones import InstitucionCatalogoResponse, InstitucionesQuery
from public_api.services import cache, cursor
from public_api.services.cache import Condiciones, Revalidacion
from public_api.services.cursor import Pagina

# El tipo del valor de orden de cada campo de `sort`, para validar el cursor. El desempate es `id` (entero).
TIPOS_ORDEN: dict[str, cursor.TipoValor] = {"codigo": str, "id": int, "nombre": str}


class InstitucionesService:
    def __init__(
        self,
        repository: Annotated[InstitucionesRepository, Depends()],
        settings: Annotated[Settings, Depends(get_settings)],
    ) -> None:
        self.repository = repository
        self.zona = ZoneInfo(settings.time_zone)
        self.max_age_s = settings.cache_max_age_s

    async def revalidar_listado(self, query: InstitucionesQuery, condiciones: Condiciones) -> Revalidacion:
        """El validador es global: los filtros (y el cursor) entran al ETag como parámetros, no a la consulta."""
        valores = await self.repository.validador()
        # Solo el ETag da 304: que una institución quede validada no mueve ninguna fecha.
        return cache.revalidar(
            "instituciones",
            query.model_dump(mode="json"),
            [valores["huella"]],
            [valores["fecha"]],
            self.zona,
            self.max_age_s,
            condiciones,
            acepta_if_modified_since=False,
        )

    async def revalidar_institucion(self, id_institucion: int, condiciones: Condiciones) -> Revalidacion | None:
        """None si la institución no existe o no se publica: el endpoint sigue y `obtener` responde 404."""
        valores = await self.repository.validador(id_institucion)
        if not valores["cantidad"]:
            return None
        return cache.revalidar(
            "institucion",
            {"id": id_institucion},
            [valores["huella"]],
            [valores["fecha"]],
            self.zona,
            self.max_age_s,
            condiciones,
            acepta_if_modified_since=False,
        )

    async def listar(self, query: InstitucionesQuery) -> tuple[list[InstitucionCatalogoResponse], CursorMeta]:
        filtros = filtros_desde(query)
        pagina = await self.pagina(query, filtros)
        # El total solo en la primera página, como en las demás colecciones.
        total = None if query.cursor else await self.repository.total(filtros)
        data = [InstitucionCatalogoResponse.from_row(fila) for fila in pagina.filas]
        meta = CursorMeta(limit=query.limit, count=len(data), total=total, next_cursor=pagina.next_cursor)
        return data, meta

    async def pagina(self, query: InstitucionesQuery, filtros: FiltrosInstituciones) -> Pagina:
        huella = cursor.huella_filtros(filtros)
        orden = parse_sort(query.sort)
        posicion = None
        if query.cursor:
            posicion = cursor.decodificar(query.cursor, query.sort, huella, TIPOS_ORDEN[orden.campo], (int,))
        pedido = PedidoPagina(
            filtros=filtros,
            orden=orden.campo,
            descendente=orden.descendente,
            limite=query.limit + 1,  # una de más para saber si hay página siguiente
            posicion=posicion,
        )
        filas = await self.repository.pagina(pedido)
        return cursor.armar_pagina(filas, query.limit, query.sort, huella, desempate=["id"])

    async def obtener(self, id_institucion: int) -> InstitucionCatalogoResponse:
        fila = await self.repository.obtener(id_institucion)
        if fila is None:
            raise NotFound("Institución no encontrada")
        return InstitucionCatalogoResponse.from_row(fila)


def filtros_desde(query: InstitucionesQuery) -> FiltrosInstituciones:
    return FiltrosInstituciones(
        codigo=query.codigo,
        nivel=None if query.nivel is None else query.nivel.value,
        vigencia=None if query.vigencia is None else query.vigencia.value,
        codigo_ministerio=query.codigo_ministerio,
    )
