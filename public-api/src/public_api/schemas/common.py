"""Piezas del contrato que comparten todos los recursos."""

import re
from enum import StrEnum
from typing import Annotated, Literal, NamedTuple

from pydantic import BaseModel, ConfigDict, Field

# Textos libres: largo acotado y sin caracteres de control (Postgres rechaza el NUL).
TextoLibre = Annotated[str, Field(min_length=1, max_length=255, pattern=r"^[^\x00-\x1f\x7f]*$")]

# Enteros que la base guarda como `integer`.
EnteroPositivo = Annotated[int, Field(ge=1, le=2147483647)]


class ResponseModel(BaseModel):
    """Base de las respuestas: en la spec, todos los campos son requeridos (también los que pueden ser null)."""

    model_config = ConfigDict(json_schema_serialization_defaults_required=True)


class QueryModel(BaseModel):
    """Base de los parámetros de query: uno desconocido responde 422."""

    model_config = ConfigDict(extra="forbid")


class TipoRegistro(StrEnum):
    """Los tres tipos de registro, con la misma etiqueta que `tipo_procedimiento.descripcion` en /registros."""

    FUNCION_COMUN = "Procedimiento administrativo de función común"
    FUNCION_ESPECIFICA = "Procedimiento administrativo de función específica"
    OTRA_TRAMITACION = "Otra Tramitación"


class Orden(NamedTuple):
    campo: str
    descendente: bool


def sort_pattern(allowed: list[str]) -> str:
    """Patrón del parámetro `sort`: así la spec declara los valores válidos."""
    return "^-?(" + "|".join(re.escape(field) for field in allowed) + ")$"


def parse_sort(sort: str) -> Orden:
    """`-campo` es descendente; `campo`, ascendente. El patrón ya validó que el campo existe."""
    return Orden(campo=sort.removeprefix("-"), descendente=sort.startswith("-"))


class CursorQuery(QueryModel):
    """Parámetros de las colecciones paginadas por cursor."""

    limit: int = Field(100, ge=1, le=100, description="Filas por página (1 a 100).", examples=[100])
    cursor: str | None = Field(
        None,
        max_length=512,
        description="Texto opaco de `meta.next_cursor` para pedir la página siguiente. Sirve solo con el mismo `sort` "
        "y los mismos filtros.",
        examples=[None],
    )


class CursorMeta(ResponseModel):
    limit: int = Field(description="Filas pedidas por página.", examples=[100])
    count: int = Field(description="Filas en esta respuesta.", examples=[100])
    total: int | None = Field(
        description="Total de filas de la consulta. Solo en la primera página (sin `cursor`); en las siguientes, null.",
        examples=[58670],
    )
    next_cursor: str | None = Field(
        max_length=512, description="Cursor de la página siguiente; null en la última.", examples=["eyJzb3J0Ijoi..."]
    )


class Links(ResponseModel):
    self: str = Field(description="Esta página (ruta y query, relativa).", examples=["/cpat/v1/registros?limit=100"])
    next: str | None = Field(
        description="Página siguiente (la misma query con el cursor nuevo); null en la última.",
        examples=["/cpat/v1/registros?limit=100&cursor=eyJzb3J0Ijoi..."],
    )


class InstitucionResponse(ResponseModel):
    codigo: str | None = Field(max_length=50, description="Código de la institución.", examples=["PE-MUN-00230"])
    nombre: str | None = Field(
        max_length=500, description="Nombre de la institución.", examples=["Municipalidad de Papudo"]
    )
    nivel: Literal["Municipalidad", "Nivel central"] | None = Field(
        description="`Municipalidad` o `Nivel central`.", examples=["Municipalidad"]
    )
    codigo_ministerio: str | None = Field(
        max_length=50, description="Código del ministerio del que depende.", examples=["PE-PRE-00000"]
    )
    ministerio: str | None = Field(max_length=500, description="Ministerio del que depende.", examples=["Presidente"])
