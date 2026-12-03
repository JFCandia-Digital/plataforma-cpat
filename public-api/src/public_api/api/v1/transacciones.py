"""GET /cpat/v1/transacciones."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response

from public_api.api.cache import condiciones_cache, no_modificado, poner_headers
from public_api.api.deps import pagination_links
from public_api.core.rate_limit import limite_transacciones
from public_api.schemas.transacciones import TransaccionesQuery, TransaccionesResponse
from public_api.services.cache import Condiciones
from public_api.services.transacciones import TransaccionesService

router = APIRouter(tags=["transacciones"])

DESCRIPCION = (
    "Transacciones de cada registro por canal y por mes en un año: una fila por registro y canal (clave `id` + "
    "`canal`). Solo registros validados por la autoridad. Hay que indicar el alcance: un registro (`id` o `codigo`), "
    "una institución (`id_institucion` o `codigo_institucion`) o todo un nivel (`nivel_institucion`); se usa el "
    "primero de esos que venga. Sin ninguno, responde 400. Un registro o una institución que no existen responden 200 "
    "con `data: []`. `canal`, `vigencia_canal` e `id_estado_transaccion` filtran el resultado; los valores van en "
    "minúsculas y sin tildes (`digital`, `no_vigente`, `nivel_central`). Cada página recalcula el año completo: "
    "`meta.total` solo viene en la primera."
)


@router.get(
    "/transacciones",
    status_code=200,
    # Se declara aparte porque la función también puede devolver un 304 (un `Response` sin cuerpo).
    response_model=TransaccionesResponse,
    operation_id="listar_transacciones",
    summary="Transacciones por registro, canal y mes",
    description=DESCRIPCION,
    # Además del límite general: es la consulta más cara.
    dependencies=[Depends(limite_transacciones)],
)
async def listar_transacciones(
    request: Request,
    response: Response,
    query: Annotated[TransaccionesQuery, Query()],
    service: Annotated[TransaccionesService, Depends()],
    condiciones: Annotated[Condiciones, Depends(condiciones_cache)],
) -> TransaccionesResponse | Response:
    revalidacion = await service.revalidar(query, condiciones)
    if revalidacion.sin_cambios:
        return no_modificado(revalidacion)
    data, meta = await service.listar(query)
    poner_headers(response, revalidacion)
    return TransaccionesResponse(data=data, meta=meta, links=pagination_links(request, meta.next_cursor))
