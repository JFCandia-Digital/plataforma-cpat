"""Reglas de registros: filtros, cursor y total solo en la primera página."""

from collections.abc import Mapping
from typing import Annotated, Any
from zoneinfo import ZoneInfo

from fastapi import Depends

from public_api.core.config import Settings, get_settings
from public_api.core.errors import NotFound
from public_api.repositories.registros import FiltrosRegistros, PedidoPagina, RegistrosRepository
from public_api.schemas.common import CursorMeta, parse_sort
from public_api.schemas.registros import PREGUNTAS_FILTRABLES, RegistroResponse, RegistrosDeInstitucionQuery
from public_api.services import cache, cursor
from public_api.services.cache import Condiciones, Revalidacion
from public_api.services.cursor import Pagina
from public_api.services.datos_personales import enmascarar_json

# El tipo del valor de orden de cada campo de `sort`, para validar el cursor. El desempate es `id` (entero).
TIPOS_ORDEN: dict[str, cursor.TipoValor] = {
    "codigo": str,
    "id": int,
    "nombre_institucion": str,
    "fecha_creacion": str,  # la vista las trae como texto ISO 8601
    "fecha_actualizacion": str,
}


class RegistrosService:
    def __init__(
        self,
        repository: Annotated[RegistrosRepository, Depends()],
        settings: Annotated[Settings, Depends(get_settings)],
    ) -> None:
        self.repository = repository
        self.zona = ZoneInfo(settings.time_zone)
        self.max_age_s = settings.cache_max_age_s

    async def revalidar_listado(
        self,
        query: RegistrosDeInstitucionQuery,
        condiciones: Condiciones,
        codigo_institucion: str | None = None,
        id_institucion: int | None = None,
    ) -> Revalidacion:
        """El validador es global: los filtros (y el cursor) entran al ETag como parámetros, no a la consulta.

        La institución viene de la ruta y entra al ETag aparte de la query.
        """
        valores = await self.repository.validador_listado()
        parametros = {
            "query": query.model_dump(mode="json"),
            "ruta": {"codigo_institucion": codigo_institucion, "id_institucion": id_institucion},
        }
        # Solo el ETag da 304: un registro que deja de publicarse o un texto del formulario corregido no mueven
        # ninguna fecha, así que If-Modified-Since respondería 304 con datos viejos.
        return cache.revalidar(
            "registros",
            parametros,
            [valores["fecha"], valores["cantidad"], valores["instituciones"], valores["textos"]],
            [valores["fecha"], valores["instituciones"]],
            self.zona,
            self.max_age_s,
            condiciones,
            acepta_if_modified_since=False,
        )

    async def revalidar_registro(self, registro_id: int, condiciones: Condiciones) -> Revalidacion | None:
        """None si el registro no existe o no se publica: el endpoint sigue y `obtener` responde 404."""
        valores = await self.repository.validador_registro(registro_id)
        if valores is None:
            return None
        # Igual que en el listado: un texto del formulario corregido no mueve la fecha del registro.
        return cache.revalidar(
            "registro",
            {"id": registro_id},
            [valores["fecha"], valores["institucion"], valores["textos"]],
            [valores["fecha"], valores["institucion"]],
            self.zona,
            self.max_age_s,
            condiciones,
            acepta_if_modified_since=False,
        )

    async def listar(
        self,
        query: RegistrosDeInstitucionQuery,
        codigo_institucion: str | None = None,
        id_institucion: int | None = None,
    ) -> tuple[list[RegistroResponse], CursorMeta]:
        """Una página de los registros de la institución de la ruta (por `codigo_institucion` o `id_institucion`)."""
        filtros = filtros_desde(query, codigo_institucion, id_institucion)
        pagina = await self.pagina(query, filtros)
        # El total solo en la primera página: no se paga el conteo en cada página.
        total = None if query.cursor else await self.repository.total(filtros)
        data = [registro_publico(fila) for fila in pagina.filas]
        meta = CursorMeta(limit=query.limit, count=len(data), total=total, next_cursor=pagina.next_cursor)
        return data, meta

    async def pagina(self, query: RegistrosDeInstitucionQuery, filtros: FiltrosRegistros) -> Pagina:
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

    async def obtener(self, registro_id: int) -> RegistroResponse:
        fila = await self.repository.obtener(registro_id)
        if fila is None:
            raise NotFound("Registro no encontrado")
        return registro_publico(fila)


def registro_publico(fila: Mapping[str, Any]) -> RegistroResponse:
    """El registro que se publica: RUT, correos y teléfonos de las respuestas (`nomina`) van enmascarados."""
    return RegistroResponse.from_row({**fila, "nomina": enmascarar_json(fila["nomina"])})


def filtros_desde(
    query: RegistrosDeInstitucionQuery, codigo_institucion: str | None, id_institucion: int | None
) -> FiltrosRegistros:
    """La institución viene de la ruta (la query no la acepta)."""
    return FiltrosRegistros(
        id=query.id,
        codigo=query.codigo,
        tipo_id=query.tipo_id,
        id_institucion=id_institucion,
        codigo_institucion=codigo_institucion,
        preguntas=preguntas_a_buscar(query),
        id_alternativa=query.id_alternativa,
    )


def preguntas_a_buscar(query: RegistrosDeInstitucionQuery) -> tuple[int, ...] | None:
    """La pregunta pedida; si solo vino la alternativa, todas las que se pueden filtrar; si no, ninguna."""
    if query.id_pregunta is not None:
        return (query.id_pregunta,)
    if query.id_alternativa is not None:
        return PREGUNTAS_FILTRABLES
    return None
