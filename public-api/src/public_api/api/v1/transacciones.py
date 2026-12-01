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
    "Transacciones de cada registro por canal y por mes en un año. Siempre se filtra por "
    "`validado_autoridad = 'Sí'`. Hay tres formas de consultar: todas las instituciones de nivel central "
    "(`tipo_institucion=Nivel central`), todas las municipalidades (`tipo_institucion=Municipalidad`), o una "
    "institución (`codigo_institucion`, `nombre_institucion`, o un registro con `id` o `codigo`). Por institución "
    "salen los canales declarados vigentes en el formulario; en nivel central y municipalidades, los canales con "
    "transacciones en el año. Cada página recalcula el año completo: `meta.total` solo viene en la primera."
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
