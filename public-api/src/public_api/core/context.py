"""El request id de la petición en curso, disponible en cualquier parte sin pasarlo como parámetro.

Un `contextvar` es como una variable global, pero cada petición (cada tarea async) ve su propio valor.
"""

import re
from contextvars import ContextVar
from uuid import uuid4

REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{8,128}$")

request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)


def request_id_desde_header(valor: str | None) -> str:
    """Usa el `X-Request-ID` del cliente si tiene un formato seguro; si no, genera uno nuevo."""
    if valor is not None and REQUEST_ID_PATTERN.fullmatch(valor):
        return valor
    return uuid4().hex


def get_request_id() -> str | None:
    return request_id_var.get()
