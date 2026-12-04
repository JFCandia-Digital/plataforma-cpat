from collections.abc import Mapping
from typing import Any

# Una fila tal como la devuelve la base; los schemas la convierten con `from_row`.
type DbRow = Mapping[Any, Any]
