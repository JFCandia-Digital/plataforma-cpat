"""Las transacciones de una institución (por código o por id), como los registros de una institución."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request, Response

from public_api.api.cache import condiciones_cache, no_modificado, poner_headers
from public_api.api.deps import pagination_links
from public_api.core.rate_limit import limite_transacciones
from public_api.schemas.transacciones import TransaccionesQuery, TransaccionesResponse
from public_api.services.cache import Condiciones
from public_api.services.transacciones import TransaccionesService

router = APIRouter(tags=["transacciones"])

DESCRIPCION_DE_INSTITUCION = (
    "Transacciones de los registros de esa institución por canal y por mes en un año: una fila por registro y "
    "canal (clave `id` + `canal`). Solo registros validados por la autoridad. `id` o `codigo` dejan un registro de "
    "esa institución. Una institución que no existe, o un registro que no es de ella, responden 200 con `data: []`. "
    "`canal` y `vigencia_canal` filtran el resultado; los valores van en minúsculas y sin tildes (`digital`, "
    "`no_vigente`). Cada página recalcula el año completo de la institución: `meta.total` solo viene en la primera."
)


@router.get(
    "/instituciones/codigo/{codigo_institucion}/transacciones",
    status_code=200,
    # Se declara aparte porque la función también puede devolver un 304 (un `Response` sin cuerpo).
    response_model=TransaccionesResponse,
    operation_id="listar_transacciones_de_institucion",
    summary="Transacciones de una institución, por su código",
    description=f"Las transacciones de una institución por su código. {DESCRIPCION_DE_INSTITUCION}",
    # Además del límite general: es la consulta más cara.
    dependencies=[Depends(limite_transacciones)],
)
async def listar_transacciones_de_institucion(
    request: Request,
    response: Response,
    codigo_institucion: Annotated[
        str,
        Path(
            pattern=r"^[A-Za-z0-9._-]{1,50}$",
            max_length=50,
            description="Código de la institución (`institucion.codigo`).",
            examples=["PE-SUP-00604"],
        ),
    ],
    query: Annotated[TransaccionesQuery, Query()],
    service: Annotated[TransaccionesService, Depends()],
    condiciones: Annotated[Condiciones, Depends(condiciones_cache)],
) -> TransaccionesResponse | Response:
    revalidacion = await service.revalidar(query, condiciones, codigo_institucion=codigo_institucion)
    if revalidacion.sin_cambios:
        return no_modificado(revalidacion)
    data, meta = await service.listar(query, codigo_institucion=codigo_institucion)
    poner_headers(response, revalidacion)
    return TransaccionesResponse(data=data, meta=meta, links=pagination_links(request, meta.next_cursor))


@router.get(
    "/instituciones/id/{id_institucion}/transacciones",
    status_code=200,
    response_model=TransaccionesResponse,
    operation_id="listar_transacciones_de_institucion_por_id",
    summary="Transacciones de una institución, por su id",
    description=f"Las transacciones de una institución por su id. {DESCRIPCION_DE_INSTITUCION}",
    dependencies=[Depends(limite_transacciones)],
)
async def listar_transacciones_de_institucion_por_id(
    request: Request,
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
    query: Annotated[TransaccionesQuery, Query()],
    service: Annotated[TransaccionesService, Depends()],
    condiciones: Annotated[Condiciones, Depends(condiciones_cache)],
) -> TransaccionesResponse | Response:
    revalidacion = await service.revalidar(query, condiciones, id_institucion=id_institucion)
    if revalidacion.sin_cambios:
        return no_modificado(revalidacion)
    data, meta = await service.listar(query, id_institucion=id_institucion)
    poner_headers(response, revalidacion)
    return TransaccionesResponse(data=data, meta=meta, links=pagination_links(request, meta.next_cursor))
