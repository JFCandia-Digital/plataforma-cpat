"""GET /cpat/v1/preguntas-respuestas."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from public_api.schemas.preguntas_respuestas import PreguntasQuery, PreguntasResponse
from public_api.services.preguntas_respuestas import PreguntasRespuestasService

router = APIRouter(tags=["preguntas-respuestas"])


@router.get(
    "/preguntas-respuestas",
    status_code=200,
    operation_id="listar_preguntas_respuestas",
    summary="Preguntas del formulario con sus alternativas",
    description=(
        "Lista las preguntas que la API publica, cada una con sus alternativas de respuesta. "
        '`llave_api` es el nombre del campo en /cpat/v1/registros y `permite_busqueda: "Sí"` '
        "indica que ese campo es un filtro de /cpat/v1/registros. Sin paginación: responde todas "
        "las preguntas que cumplen los filtros."
    ),
)
async def listar_preguntas_respuestas(
    query: Annotated[PreguntasQuery, Query()],
    service: Annotated[PreguntasRespuestasService, Depends()],
) -> PreguntasResponse:
    return await service.listar(query)
