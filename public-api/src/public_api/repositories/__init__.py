from collections.abc import Mapping
from typing import Annotated, Any

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncConnection

from public_api.db.session import get_connection

# Una fila tal como la devuelve la base; los schemas la convierten con `from_row`.
type DbRow = Mapping[Any, Any]

# La conexión que reciben los repositorios. `scope="function"`: vuelve al pool apenas termina el endpoint, antes de
# enviar la respuesta. Por defecto FastAPI la devolvería después de enviarla, y una página de 100 registros pesa
# ~560 KB: unos pocos clientes que leen lento retendrían todas las conexiones del pool. Los repositorios leen todas
# las filas antes de retornar (`.all()`, `.one()`), así que nada usa la conexión después del endpoint.
# SonarQube marca `scope` como argumento inesperado porque usa una definición anterior de FastAPI: existe en
# `Depends` desde la 0.121. Por eso la línea lleva la supresión de Sonar al final.
Conexion = Annotated[AsyncConnection, Depends(get_connection, scope="function")]  # NOSONAR
