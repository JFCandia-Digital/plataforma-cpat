"""Reglas de transacciones: elegir cómo llamar a la función, validar el año, y paginar."""

from datetime import datetime
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import Depends

from public_api.core.config import Settings, get_settings
from public_api.core.errors import BadRequest
from public_api.repositories.transacciones import (
    ConsultaTransacciones,
    FiltrosTransacciones,
    LlamadaFuncion,
    PedidoTransacciones,
    TransaccionesRepository,
)
from public_api.schemas.common import parse_sort
from public_api.schemas.transacciones import TransaccionesMeta, TransaccionesQuery, TransaccionResponse
from public_api.services import cache, cursor
from public_api.services.cache import Condiciones, Revalidacion

# El tipo del valor de orden de cada campo de `sort`, para validar el cursor. El desempate es `id` (entero) y `canal`.
TIPOS_ORDEN: dict[str, cursor.TipoValor] = {
    "nombre_institucion": str,
    "nombre": str,
    "codigo": str,
    "canal": str,
    "total": int,  # bigint
}


class TransaccionesService:
    def __init__(
        self,
        repository: Annotated[TransaccionesRepository, Depends()],
        settings: Annotated[Settings, Depends(get_settings)],
    ) -> None:
        self.repository = repository
        self.anio_min = settings.transacciones_anio_min
        self.zona = ZoneInfo(settings.time_zone)
        self.max_age_s = settings.cache_max_age_s

    async def revalidar(
        self,
        query: TransaccionesQuery,
        condiciones: Condiciones,
        codigo_institucion: str | None = None,
        id_institucion: int | None = None,
    ) -> Revalidacion:
        """La institución viene de la ruta y entra al ETag aparte de la query."""
        # Primero el año: un año fuera de rango es 400, nunca 304.
        self.validar_anio(query.anio)
        valores = await self.repository.validador(query.anio)
        parametros = {
            "query": query.model_dump(mode="json"),
            "ruta": {"codigo_institucion": codigo_institucion, "id_institucion": id_institucion},
        }
        return cache.revalidar(
            "transacciones",
            parametros,
            [
                valores[nombre]
                for nombre in ("transacciones", "cantidad", "registros", "instituciones", "periodo", "estados")
            ],
            [valores["transacciones"], valores["registros"], valores["instituciones"]],
            self.zona,
            self.max_age_s,
            condiciones,
        )

    async def listar(
        self,
        query: TransaccionesQuery,
        codigo_institucion: str | None = None,
        id_institucion: int | None = None,
    ) -> tuple[list[TransaccionResponse], TransaccionesMeta]:
        """Una página de las transacciones de la institución de la ruta (`codigo_institucion` o `id_institucion`)."""
        self.validar_anio(query.anio)
        consulta = await self.armar_consulta(query, codigo_institucion, id_institucion)
        if consulta is None:
            # No existe una institución con ese código: no hay nada que consultar.
            meta = TransaccionesMeta(limit=query.limit, count=0, total=0, next_cursor=None, anio=query.anio)
            return [], meta
        huella = cursor.huella_filtros(consulta)
        orden = parse_sort(query.sort)
        posicion = None
        if query.cursor:
            posicion = cursor.decodificar(query.cursor, query.sort, huella, TIPOS_ORDEN[orden.campo], (int, str))
        filas = await self.repository.pagina(
            PedidoTransacciones(
                consulta=consulta,
                orden=orden.campo,
                descendente=orden.descendente,
                limite=query.limit + 1,  # una de más para saber si hay página siguiente
                posicion=posicion,
            )
        )
        pagina = cursor.armar_pagina(filas, query.limit, query.sort, huella, desempate=["id", "canal"])
        total: int | None = None  # el total va solo en la primera página (sin cursor)
        if not query.cursor:
            total = filas[0]["total_filas"] if filas else 0
        data = [TransaccionResponse.from_row(fila) for fila in pagina.filas]
        meta = TransaccionesMeta(
            limit=query.limit, count=len(data), total=total, next_cursor=pagina.next_cursor, anio=query.anio
        )
        return data, meta

    def validar_anio(self, anio: int) -> None:
        anio_actual = datetime.now(self.zona).year
        if not self.anio_min <= anio <= anio_actual:
            raise BadRequest(
                f"No hay datos publicados para {anio}",
                errors=[{"parameter": "anio", "message": f"Debe estar entre {self.anio_min} y {anio_actual}"}],
            )

    async def armar_consulta(
        self, query: TransaccionesQuery, codigo_institucion: str | None, id_institucion: int | None
    ) -> ConsultaTransacciones | None:
        """Los argumentos de la función según la ruta. None: no existe una institución con ese código.

        La institución viene de la ruta (por código se busca su id); `id` y `codigo` filtran un registro dentro de
        ella.
        """
        if codigo_institucion is not None:
            encontradas = await self.repository.buscar_instituciones(codigo_institucion)
            if not encontradas:
                return None
            id_institucion = encontradas[0]["id"]
        if id_institucion is None:
            raise ValueError("Falta la institución de la ruta: `codigo_institucion` o `id_institucion`")
        llamada = LlamadaFuncion(
            anio=query.anio,
            id_institucion=id_institucion,
            id_registro=query.id,
            codigo_registro=query.codigo,
        )
        filtros = FiltrosTransacciones(canal=query.canal, vigencia_canal=query.vigencia_canal)
        return ConsultaTransacciones(llamada, filtros)
