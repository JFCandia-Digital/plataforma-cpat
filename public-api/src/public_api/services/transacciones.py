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

    async def revalidar(self, query: TransaccionesQuery, condiciones: Condiciones) -> Revalidacion:
        # Primero el año: un año fuera de rango es 400, nunca 304.
        self.validar_anio(query.anio)
        valores = await self.repository.validador(query.anio)
        return cache.revalidar(
            "transacciones",
            query.model_dump(mode="json"),
            [
                valores[nombre]
                for nombre in ("transacciones", "cantidad", "registros", "instituciones", "periodo", "estados")
            ],
            [valores["transacciones"], valores["registros"], valores["instituciones"]],
            self.zona,
            self.max_age_s,
            condiciones,
        )

    async def listar(self, query: TransaccionesQuery) -> tuple[list[TransaccionResponse], TransaccionesMeta]:
        self.validar_anio(query.anio)
        consulta = await self.armar_consulta(query)
        if consulta is None:
            # La institución pedida no existe (o no calza con `id_institucion`): no hay nada que consultar.
            meta = TransaccionesMeta(limit=query.limit, count=0, total=0, next_cursor=None, anio=query.anio)
            return [], meta
        huella = cursor.huella_filtros(consulta)
        posicion = cursor.decodificar(query.cursor, query.sort, huella) if query.cursor else None
        orden = parse_sort(query.sort)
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

    async def armar_consulta(self, query: TransaccionesQuery) -> ConsultaTransacciones | None:
        """Los argumentos de la función según lo que vino. None: la consulta no puede tener filas.

        La función usa el primero que venga: un registro (`id`, `codigo`), una institución o un nivel.
        """
        filtros = FiltrosTransacciones(
            canal=query.canal,
            vigencia_canal=query.vigencia_canal,
            id_estado_transaccion=query.id_estado_transaccion,
        )
        id_institucion = query.id_institucion
        if query.codigo_institucion is not None:
            encontradas = await self.repository.buscar_instituciones(query.codigo_institucion)
            if not encontradas or (id_institucion is not None and encontradas[0]["id"] != id_institucion):
                return None
            id_institucion = encontradas[0]["id"]
        viene_registro = query.id is not None or query.codigo is not None
        if not viene_registro and id_institucion is None and query.nivel_institucion is None:
            raise BadRequest(
                "Falta `nivel_institucion`, una institución (`id_institucion`, `codigo_institucion`) o un registro "
                "(`id`, `codigo`)",
                errors=[{"parameter": "nivel_institucion", "message": "Obligatorio sin institución ni registro"}],
            )
        llamada = LlamadaFuncion(
            anio=query.anio,
            nivel_institucion=query.nivel_institucion,
            id_institucion=id_institucion,
            id_registro=query.id,
            codigo_registro=query.codigo,
        )
        return ConsultaTransacciones(llamada, filtros)
