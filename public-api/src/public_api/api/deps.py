"""Lo que comparten los endpoints HTTP."""

from fastapi import Request

from public_api.schemas.common import Links


def pagination_links(request: Request, next_cursor: str | None) -> Links:
    """`self` y `next` relativos (ruta + query), sin usar el header Host; `next` = misma query con el cursor nuevo."""
    url = request.url
    actual = url.path + ("?" + url.query if url.query else "")
    if next_cursor is None:
        return Links(self=actual, next=None)
    siguiente = url.include_query_params(cursor=next_cursor)
    return Links(self=actual, next=siguiente.path + "?" + siguiente.query)
