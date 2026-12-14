"""GET /api/v1/instituciones y GET /api/v1/instituciones/{id_institucion}."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request, Response

from public_api.api.cache import condiciones_cache, no_modificado, poner_headers
from public_api.api.deps import pagination_links
from public_api.schemas.instituciones import InstitucionesQuery, InstitucionesResponse, InstitucionItemResponse
from public_api.services.cache import Condiciones
from public_api.services.instituciones import InstitucionesService

router = APIRouter(tags=["instituciones"])


@router.get(
    "/instituciones",
    status_code=200,
    # Se declara aparte porque la función también puede devolver un 304 (un `Response` sin cuerpo).
    response_model=InstitucionesResponse,
    operation_id="listar_instituciones",
    summary="Instituciones del catálogo",
    description=(
        "Las instituciones validadas por la autoridad: las mismas cuyos registros y transacciones publica la API. "
        "Su `id` y su `codigo` son los de `/instituciones/id/{id_institucion}/…` e "
        "`/instituciones/codigo/{codigo_institucion}/…`. Filtros: `codigo`, `nivel`, `vigencia` y "
        "`codigo_ministerio`, por igualdad exacta; no hay búsqueda por texto. `sort` ordena por `codigo`, `id` o "
        "`nombre` (con `-` delante, descendente). Paginación por cursor: `meta.total` solo viene en la primera página."
    ),
)
async def listar_instituciones(
    request: Request,
    response: Response,
    query: Annotated[InstitucionesQuery, Query()],
    service: Annotated[InstitucionesService, Depends()],
    condiciones: Annotated[Condiciones, Depends(condiciones_cache)],
) -> InstitucionesResponse | Response:
    revalidacion = await service.revalidar_listado(query, condiciones)
    if revalidacion.sin_cambios:
        return no_modificado(revalidacion)
    data, meta = await service.listar(query)
    poner_headers(response, revalidacion)
    return InstitucionesResponse(data=data, meta=meta, links=pagination_links(request, meta.next_cursor))


@router.get(
    "/instituciones/{id_institucion}",
    status_code=200,
    response_model=InstitucionItemResponse,
    operation_id="obtener_institucion",
    summary="Detalle de una institución",
    description="Una institución por su `id`. 404 si no existe o no está validada por la autoridad.",
)
async def obtener_institucion(
    response: Response,
    id_institucion: Annotated[
        int,
        Path(
            ge=1,
            le=2147483647,
            description="Identificador de la institución (`institucion.id`).",
            examples=[604],
        ),
    ],
    service: Annotated[InstitucionesService, Depends()],
    condiciones: Annotated[Condiciones, Depends(condiciones_cache)],
) -> InstitucionItemResponse | Response:
    revalidacion = await service.revalidar_institucion(id_institucion, condiciones)
    if revalidacion is not None and revalidacion.sin_cambios:
        return no_modificado(revalidacion)
    data = await service.obtener(id_institucion)  # 404 si no existe
    if revalidacion is not None:
        poner_headers(response, revalidacion)
    return InstitucionItemResponse(data=data)
