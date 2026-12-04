"""Paginación por cursor (keyset), solo la parte SQL.

Keyset: en vez de saltar N filas (OFFSET, que se pone lento en páginas profundas), la página
siguiente pide "las filas que van después de la última que vi". El orden siempre es
`(columna IS NULL), columna <dir>, <desempate>`: los NULL al final y un desempate único
para que dos filas nunca empaten.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import sqlalchemy as sa
from sqlalchemy.sql.elements import ColumnElement


@dataclass(frozen=True)
class Posicion:
    """La última fila de la página anterior: su valor de orden y su desempate."""

    valor: Any
    desempate: tuple[Any, ...]


def orden_keyset(
    columna: ColumnElement[Any], descendente: bool, desempate: Sequence[ColumnElement[Any]]
) -> list[ColumnElement[Any]]:
    direccion = columna.desc() if descendente else columna.asc()
    return [columna.is_(None), direccion, *desempate]


def keyset_condition(
    columna: ColumnElement[Any], descendente: bool, desempate: Sequence[ColumnElement[Any]], posicion: Posicion
) -> ColumnElement[bool]:
    """Las filas que van después de `posicion` en el orden de `orden_keyset`."""
    desempate_mayor = sa.tuple_(*desempate) > sa.tuple_(*posicion.desempate)
    if posicion.valor is None:
        # La última fila ya estaba entre los NULL (al final): solo quedan otros NULL.
        return sa.and_(columna.is_(None), desempate_mayor)
    despues = columna < posicion.valor if descendente else columna > posicion.valor
    return sa.or_(
        despues,
        sa.and_(columna == posicion.valor, desempate_mayor),
        columna.is_(None),
    )
