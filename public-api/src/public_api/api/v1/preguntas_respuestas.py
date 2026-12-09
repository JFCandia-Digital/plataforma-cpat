"""GET /cpat/v1/preguntas-respuestas."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from public_api.api.cache import condiciones_cache, no_modificado, poner_headers
from public_api.schemas.preguntas_respuestas import PreguntasQuery, PreguntasResponse
from public_api.services.cache import Condiciones
from public_api.services.preguntas_respuestas import PreguntasRespuestasService

router = APIRouter(tags=["preguntas-respuestas"])


@router.get(
    "/preguntas-respuestas",
    status_code=200,
    # Se declara aparte porque la función también puede devolver un 304 (un `Response` sin cuerpo).
    response_model=PreguntasResponse,
    operation_id="listar_preguntas_respuestas",
    summary="Preguntas del formulario con sus alternativas",
    description=(
        "Lista las preguntas que la API publica, cada una con sus alternativas de respuesta: es el catálogo de "
        "`id_pregunta` e `id_alternativa` de `nomina` en los registros, y de los filtros `id_pregunta` e "
        "`id_alternativa` de los registros de una institución. Sin paginación: responde todas las preguntas que "
        "cumplen los filtros."
    ),
)
async def listar_preguntas_respuestas(
    response: Response,
    query: Annotated[PreguntasQuery, Query()],
    service: Annotated[PreguntasRespuestasService, Depends()],
    condiciones: Annotated[Condiciones, Depends(condiciones_cache)],
) -> PreguntasResponse | Response:
    revalidacion = await service.revalidar(query, condiciones)
    if revalidacion.sin_cambios:
        return no_modificado(revalidacion)
    poner_headers(response, revalidacion)
    return await service.listar(query)
