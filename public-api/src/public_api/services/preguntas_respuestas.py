"""Reglas de preguntas y respuestas: traduce los parámetros públicos a filtros de la base."""

from typing import Annotated

from fastapi import Depends

from public_api.repositories.preguntas_respuestas import FiltrosPreguntas, PreguntasRespuestasRepository
from public_api.schemas.common import parse_sort
from public_api.schemas.preguntas_respuestas import (
    PreguntaResponse,
    PreguntasQuery,
    PreguntasResponse,
    TotalMeta,
    aplicaciones_de,
)


class PreguntasRespuestasService:
    def __init__(self, repository: Annotated[PreguntasRespuestasRepository, Depends()]) -> None:
        self.repository = repository

    async def listar(self, query: PreguntasQuery) -> PreguntasResponse:
        rows = await self.repository.listar(filtros_desde(query))
        data = [PreguntaResponse.from_row(row) for row in rows]
        return PreguntasResponse(data=data, meta=TotalMeta(total=len(data)))


def filtros_desde(query: PreguntasQuery) -> FiltrosPreguntas:
    """`permite_busqueda` (Sí/No) es `busqueda_api` (true/false); `tipo_registro` son los valores de `aplicacion`."""
    orden = parse_sort(query.sort)
    return FiltrosPreguntas(
        orden=orden.campo,
        descendente=orden.descendente,
        id_pregunta=query.id_pregunta,
        llave_api=query.llave_api,
        seccion=query.seccion,
        busqueda_api=None if query.permite_busqueda is None else query.permite_busqueda == "Sí",
        aplicaciones=None if query.tipo_registro is None else aplicaciones_de(query.tipo_registro),
        q=query.q,
    )
