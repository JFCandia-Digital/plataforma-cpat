"""GET /cpat/v1/registros, /cpat/v1/registros/{registro_id} y los registros de una institución (por código o por id)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request, Response

from public_api.api.cache import condiciones_cache, no_modificado, poner_headers
from public_api.api.deps import pagination_links
from public_api.schemas.registros import (
    RegistroItemResponse,
    RegistrosDeInstitucionQuery,
    RegistrosQuery,
    RegistrosResponse,
)
from public_api.services.cache import Condiciones
from public_api.services.registros import RegistrosService

router = APIRouter(tags=["registros"])

DESCRIPCION_LISTADO = (
    "Registros del catálogo (procedimientos y tramitaciones). Solo se publican registros con código y validados "
    "por la autoridad. Las respuestas del formulario vienen en `nomina`. Se filtra por datos del registro, de su "
    "institución y por las respuestas de `nomina.caracterizacion` (`id_pregunta`, `id_alternativa`, con los ids de "
    "/cpat/v1/preguntas-respuestas); no hay búsqueda por texto. Paginación por cursor: `meta.total` solo viene en "
    "la primera página."
)
DESCRIPCION_DE_INSTITUCION = (
    "con los mismos filtros (salvo los de institución, que ya vienen en la ruta), orden y paginación que "
    "/cpat/v1/registros. Ojo: `codigo` filtra por el código del **registro** dentro de la institución. Una "
    "institución sin registros, o que no existe, responde 200 con `data: []`."
)


@router.get(
    "/registros",
    status_code=200,
    # Se declara aparte porque la función también puede devolver un 304 (un `Response` sin cuerpo).
    response_model=RegistrosResponse,
    operation_id="listar_registros",
    summary="Listado de registros del catálogo",
    description=DESCRIPCION_LISTADO,
)
async def listar_registros(
    request: Request,
    response: Response,
    query: Annotated[RegistrosQuery, Query()],
    service: Annotated[RegistrosService, Depends()],
    condiciones: Annotated[Condiciones, Depends(condiciones_cache)],
) -> RegistrosResponse | Response:
    revalidacion = await service.revalidar_listado(query, condiciones)
    if revalidacion.sin_cambios:
        return no_modificado(revalidacion)
    data, meta = await service.listar(query)
    poner_headers(response, revalidacion)
    return RegistrosResponse(data=data, meta=meta, links=pagination_links(request, meta.next_cursor))


@router.get(
    "/registros/{registro_id}",
    status_code=200,
    response_model=RegistroItemResponse,
    operation_id="obtener_registro",
    summary="Detalle de un registro",
    description="Un registro por su `id` numérico. 404 si no existe o no es publicable.",
)
async def obtener_registro(
    response: Response,
    registro_id: Annotated[int, Path(ge=1, le=2147483647, description="`id` del registro.", examples=[6])],
    service: Annotated[RegistrosService, Depends()],
    condiciones: Annotated[Condiciones, Depends(condiciones_cache)],
) -> RegistroItemResponse | Response:
    revalidacion = await service.revalidar_registro(registro_id, condiciones)
    if revalidacion is not None and revalidacion.sin_cambios:
        return no_modificado(revalidacion)
    data = await service.obtener(registro_id)  # 404 si no existe
    if revalidacion is not None:
        poner_headers(response, revalidacion)
    return RegistroItemResponse(data=data)


@router.get(
    "/instituciones/codigo/{codigo_institucion}/registros",
    status_code=200,
    response_model=RegistrosResponse,
    operation_id="listar_registros_de_institucion",
    summary="Registros de una institución, por su código",
    description=f"Los registros de una institución por su código, {DESCRIPCION_DE_INSTITUCION}",
)
async def listar_registros_de_institucion(
    request: Request,
    codigo_institucion: Annotated[
        str,
        Path(
            pattern=r"^[A-Za-z0-9._-]{1,50}$",
            max_length=50,
            description="Código de la institución (`institucion.codigo`).",
            examples=["PE-SUP-00604"],
        ),
    ],
    query: Annotated[RegistrosDeInstitucionQuery, Query()],
    service: Annotated[RegistrosService, Depends()],
    condiciones: Annotated[Condiciones, Depends(condiciones_cache)],
    response: Response,
) -> RegistrosResponse | Response:
    revalidacion = await service.revalidar_listado(query, condiciones, codigo_institucion=codigo_institucion)
    if revalidacion.sin_cambios:
        return no_modificado(revalidacion)
    data, meta = await service.listar(query, codigo_institucion=codigo_institucion)
    poner_headers(response, revalidacion)
    return RegistrosResponse(data=data, meta=meta, links=pagination_links(request, meta.next_cursor))


@router.get(
    "/instituciones/id/{id_institucion}/registros",
    status_code=200,
    response_model=RegistrosResponse,
    operation_id="listar_registros_de_institucion_por_id",
    summary="Registros de una institución, por su id",
    description=f"Los registros de una institución por su id, {DESCRIPCION_DE_INSTITUCION}",
)
async def listar_registros_de_institucion_por_id(
    request: Request,
    id_institucion: Annotated[
        int,
        Path(
            ge=1,
            le=2147483647,
            description="Identificador de la institución (`institucion.id`).",
            examples=[604],
        ),
    ],
    query: Annotated[RegistrosDeInstitucionQuery, Query()],
    service: Annotated[RegistrosService, Depends()],
    condiciones: Annotated[Condiciones, Depends(condiciones_cache)],
    response: Response,
) -> RegistrosResponse | Response:
    revalidacion = await service.revalidar_listado(query, condiciones, id_institucion=id_institucion)
    if revalidacion.sin_cambios:
        return no_modificado(revalidacion)
    data, meta = await service.listar(query, id_institucion=id_institucion)
    poner_headers(response, revalidacion)
    return RegistrosResponse(data=data, meta=meta, links=pagination_links(request, meta.next_cursor))
