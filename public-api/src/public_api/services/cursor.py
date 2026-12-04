"""El cursor de paginación: qué lleva, cómo se codifica y cómo se arma una página.

El cursor es un JSON en base64url (texto opaco para el cliente) con el valor de orden y el
desempate de la última fila, el `sort` usado y una huella de los filtros. No va firmado: sus
valores llegan a la base como bind params, así que alterarlo no permite inyectar nada.
"""

import base64
import hashlib
import json
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from typing import Any

from public_api.core.errors import BadRequest
from public_api.repositories import DbRow
from public_api.repositories.paginacion import Posicion


@dataclass(frozen=True)
class Pagina:
    filas: Sequence[DbRow]
    next_cursor: str | None


def huella_filtros(filtros: Any) -> str:
    """Hash corto de los filtros (un dataclass): un cursor solo sirve para la misma consulta."""
    texto = json.dumps(asdict(filtros), sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(texto.encode()).hexdigest()[:16]


def codificar(sort: str, huella: str, posicion: Posicion) -> str:
    datos = {"sort": sort, "filtros": huella, "valor": posicion.valor, "desempate": list(posicion.desempate)}
    texto = json.dumps(datos, separators=(",", ":"), ensure_ascii=False)
    return base64.urlsafe_b64encode(texto.encode()).decode().rstrip("=")


def cursor_invalido(motivo: str) -> BadRequest:
    return BadRequest(
        "El cursor no es válido para esta consulta",
        errors=[{"parameter": "cursor", "message": motivo}],
    )


def decodificar(cursor: str, sort: str, huella: str) -> Posicion:
    """Devuelve la posición, o 400 si el cursor está dañado o es de otra consulta (otro sort u otros filtros)."""
    try:
        relleno = "=" * (-len(cursor) % 4)
        datos = json.loads(base64.urlsafe_b64decode(cursor + relleno))
        posicion = Posicion(valor=datos["valor"], desempate=tuple(datos["desempate"]))
        mismo_sort, mismos_filtros = datos["sort"] == sort, datos["filtros"] == huella
    # ValueError cubre el base64 dañado (binascii.Error), el JSON inválido y los bytes que no son UTF-8.
    except (ValueError, KeyError, TypeError) as exc:
        raise cursor_invalido("No se pudo leer el cursor") from exc
    if not (mismo_sort and mismos_filtros):
        raise cursor_invalido("El cursor es de otra consulta: usa el mismo sort y los mismos filtros")
    return posicion


def armar_pagina(filas: Sequence[DbRow], limite: int, sort: str, huella: str, desempate: list[str]) -> Pagina:
    """Se pidieron `limite + 1` filas: si sobra una, hay página siguiente y el cursor apunta a la última mostrada."""
    if len(filas) <= limite:
        return Pagina(filas=filas, next_cursor=None)
    ultima = filas[limite - 1]
    posicion = Posicion(valor=ultima["valor_orden"], desempate=tuple(ultima[campo] for campo in desempate))
    return Pagina(filas=filas[:limite], next_cursor=codificar(sort, huella, posicion))
