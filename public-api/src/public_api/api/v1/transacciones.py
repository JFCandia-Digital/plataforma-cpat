"""GET /cpat/v1/transacciones."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from public_api.api.deps import pagination_links
from public_api.schemas.transacciones import TransaccionesQuery, TransaccionesResponse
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
    operation_id="listar_transacciones",
    summary="Transacciones por registro, canal y mes",
    description=DESCRIPCION,
)
async def listar_transacciones(
    request: Request,
    query: Annotated[TransaccionesQuery, Query()],
    service: Annotated[TransaccionesService, Depends()],
) -> TransaccionesResponse:
    data, meta = await service.listar(query)
    return TransaccionesResponse(data=data, meta=meta, links=pagination_links(request, meta.next_cursor))
