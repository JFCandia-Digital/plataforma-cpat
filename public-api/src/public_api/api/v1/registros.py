"""GET /cpat/v1/registros, /cpat/v1/registros/{registro_id} y /cpat/v1/instituciones/{codigo_institucion}/registros."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request

from public_api.api.deps import pagination_links
from public_api.schemas.registros import RegistroItemResponse, RegistrosQuery, RegistrosResponse
from public_api.services.registros import RegistrosService

router = APIRouter(tags=["registros"])

DESCRIPCION_LISTADO = (
    "Registros del catálogo (procedimientos y tramitaciones). Solo se publican registros con código y validados "
    "por la autoridad. Los filtros de texto comparan por igualdad exacta sin distinguir mayúsculas ni espacios en "
    "los extremos. Los filtros de respuestas son los que /cpat/v1/preguntas-respuestas marca con "
    '`permite_busqueda: "Sí"`. Paginación por cursor: `meta.total` solo viene en la primera página.'
)


@router.get(
    "/registros",
    status_code=200,
    operation_id="listar_registros",
    summary="Listado de registros del catálogo",
    description=DESCRIPCION_LISTADO,
)
async def listar_registros(
    request: Request,
    query: Annotated[RegistrosQuery, Query()],
    service: Annotated[RegistrosService, Depends()],
) -> RegistrosResponse:
    data, meta = await service.listar(query)
    return RegistrosResponse(data=data, meta=meta, links=pagination_links(request, meta.next_cursor))


@router.get(
    "/registros/{registro_id}",
    status_code=200,
    operation_id="obtener_registro",
    summary="Detalle de un registro",
    description="Un registro por su `id` numérico. 404 si no existe o no es publicable.",
)
async def obtener_registro(
    registro_id: Annotated[int, Path(ge=1, le=2147483647, description="`id` del registro.", examples=[123])],
    service: Annotated[RegistrosService, Depends()],
) -> RegistroItemResponse:
    return RegistroItemResponse(data=await service.obtener(registro_id))


@router.get(
    "/instituciones/{codigo_institucion}/registros",
    status_code=200,
    operation_id="listar_registros_de_institucion",
    summary="Registros de una institución",
    description=(
        "Los registros de una institución, con los mismos filtros, orden y paginación que /cpat/v1/registros. "
        "Ojo: `codigo` filtra por el código del **registro** dentro de la institución. Una institución sin "
        "registros responde 200 con `data: []`."
    ),
)
async def listar_registros_de_institucion(
    request: Request,
    codigo_institucion: Annotated[
        str,
        Path(
            pattern=r"^[A-Za-z0-9._-]{1,50}$",
            description="Código de la institución (`institucion.codigo`).",
            examples=["PE-MUN-00230"],
        ),
    ],
    query: Annotated[RegistrosQuery, Query()],
    service: Annotated[RegistrosService, Depends()],
) -> RegistrosResponse:
    data, meta = await service.listar(query, codigo_institucion)
    return RegistrosResponse(data=data, meta=meta, links=pagination_links(request, meta.next_cursor))
