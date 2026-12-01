"""Lo HTTP de la caché condicional: leer los headers del cliente y armar el 304 o poner los headers en el 200.

La decisión (¿cambió o no?) la toma el service (`services/cache.py`); aquí solo se traduce a HTTP.
"""

from typing import Annotated

from fastapi import Header, Response

from public_api.services.cache import Condiciones, Revalidacion


def condiciones_cache(
    if_none_match: Annotated[
        str | None,
        Header(
            alias="If-None-Match",
            max_length=1024,
            description="ETag de una respuesta anterior: si no cambió, responde 304 sin cuerpo.",
        ),
    ] = None,
    if_modified_since: Annotated[
        str | None,
        Header(
            alias="If-Modified-Since",
            max_length=64,
            description="Fecha HTTP de una respuesta anterior: si no cambió desde entonces, responde 304. "
            "Se ignora si viene `If-None-Match`.",
        ),
    ] = None,
) -> Condiciones:
    """Dependencia: `alias` es el nombre del header (sin él, FastAPI lo deduce del parámetro: `if-none-match`)."""
    return Condiciones(if_none_match=if_none_match, if_modified_since=if_modified_since)


def no_modificado(revalidacion: Revalidacion) -> Response:
    """304: sin cuerpo, con los mismos ETag, Last-Modified y Cache-Control que tendría el 200."""
    return Response(status_code=304, headers=revalidacion.headers())


def poner_headers(response: Response, revalidacion: Revalidacion) -> None:
    """En el 200: los headers puestos en el `response` que FastAPI inyecta se copian a la respuesta final."""
    response.headers.update(revalidacion.headers())
