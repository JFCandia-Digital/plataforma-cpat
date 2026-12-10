"""Caché condicional: ETag y Last-Modified a partir de un validador barato, y la decisión de responder 304.

Un ETag es una huella de la respuesta: el cliente la guarda y la devuelve en `If-None-Match`. Si coincide, se
responde 304 sin cuerpo y el cliente reutiliza lo que ya tenía. Es **débil** (`W/"…"`): dos respuestas con la
misma huella son equivalentes, no idénticas byte a byte.

La huella no es un hash de la respuesta (habría que calcularla entera): sale de la versión del contrato, el
recurso, los parámetros y unos pocos valores baratos de la base que cambian cuando cambian los datos.
"""

import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import format_datetime, parsedate_to_datetime
from typing import Any
from zoneinfo import ZoneInfo

from public_api.core.config import API_VERSION


@dataclass(frozen=True)
class Condiciones:
    """Los headers condicionales tal como llegaron; el endpoint los pasa como texto."""

    if_none_match: str | None = None
    if_modified_since: str | None = None


@dataclass(frozen=True)
class Revalidacion:
    etag: str
    last_modified: datetime | None  # en UTC y sin microsegundos (HTTP solo maneja segundos)
    cache_control: str
    sin_cambios: bool

    def headers(self) -> dict[str, str]:
        headers = {"ETag": self.etag, "Cache-Control": self.cache_control}
        if self.last_modified is not None:
            headers["Last-Modified"] = format_datetime(self.last_modified, usegmt=True)
        return headers


def revalidar(
    recurso: str,
    parametros: Mapping[str, Any],
    valores: Sequence[Any],
    fechas: Sequence[datetime | None],
    zona: ZoneInfo,
    max_age_s: int,
    condiciones: Condiciones,
    *,
    acepta_if_modified_since: bool = True,
) -> Revalidacion:
    """`valores` arman el ETag; `fechas` (en hora local, como las guarda la base) el Last-Modified.

    Con `acepta_if_modified_since=False` solo el ETag puede dar 304: para los recursos que cambian sin que se mueva
    ninguna fecha. El Last-Modified se sigue enviando (es parte del contrato), pero no decide.
    """
    etag = calcular_etag(recurso, parametros, valores)
    last_modified = ultima_modificacion(fechas, zona)
    return Revalidacion(
        etag=etag,
        last_modified=last_modified,
        cache_control=f"public, max-age={max_age_s}",
        sin_cambios=sin_cambios(condiciones, etag, last_modified if acepta_if_modified_since else None),
    )


def calcular_etag(recurso: str, parametros: Mapping[str, Any], valores: Sequence[Any]) -> str:
    contenido = json.dumps([API_VERSION, recurso, parametros, valores], sort_keys=True, default=str)
    return f'W/"{hashlib.sha256(contenido.encode()).hexdigest()[:32]}"'


def ultima_modificacion(fechas: Sequence[datetime | None], zona: ZoneInfo) -> datetime | None:
    """La más reciente. La base guarda `timestamp` sin zona en hora de Chile: se interpreta en `TIME_ZONE`."""
    presentes = [fecha for fecha in fechas if fecha is not None]
    if not presentes:
        return None
    mas_reciente = max(presentes)
    return mas_reciente.replace(tzinfo=zona).astimezone(UTC).replace(microsecond=0)


def sin_cambios(condiciones: Condiciones, etag: str, last_modified: datetime | None) -> bool:
    # RFC 9110: si viene If-None-Match, If-Modified-Since no se mira.
    if condiciones.if_none_match is not None:
        return etag_coincide(condiciones.if_none_match, etag)
    if condiciones.if_modified_since is not None and last_modified is not None:
        desde = leer_fecha_http(condiciones.if_modified_since)
        return desde is not None and desde >= last_modified
    return False


def etag_coincide(if_none_match: str, etag: str) -> bool:
    """`If-None-Match` puede traer varios ETag separados por coma, o `*`. Se comparan sin el `W/`."""
    if if_none_match.strip() == "*":
        return True
    propio = etag.removeprefix("W/")
    return any(candidato.strip().removeprefix("W/") == propio for candidato in if_none_match.split(","))


def leer_fecha_http(valor: str) -> datetime | None:
    """Una fecha HTTP (`Tue, 01 Dec 2026 12:00:00 GMT`). Inválida o en el futuro → se ignora."""
    try:
        fecha = parsedate_to_datetime(valor)
    except (TypeError, ValueError):
        return None
    if fecha.tzinfo is None:
        fecha = fecha.replace(tzinfo=UTC)
    return None if fecha > datetime.now(UTC) else fecha
