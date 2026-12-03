"""SQL que usan registros y transacciones."""

from typing import Any

import sqlalchemy as sa
from sqlalchemy.sql.elements import ColumnElement


def texto_igual(columna: ColumnElement[Any], valor: str) -> ColumnElement[bool]:
    """Igualdad exacta sin distinguir mayúsculas ni espacios en los extremos."""
    return sa.func.lower(sa.func.trim(columna)) == sa.func.lower(sa.func.trim(valor))
