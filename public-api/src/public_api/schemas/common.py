"""Piezas del contrato que comparten todos los recursos."""

import re
from dataclasses import dataclass
from enum import StrEnum
from typing import Annotated, Any, NamedTuple

from pydantic import BaseModel, ConfigDict, Field, GetJsonSchemaHandler
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import CoreSchema

# Textos libres: largo acotado y sin caracteres de control (Postgres rechaza el NUL).
TextoLibre = Annotated[str, Field(min_length=1, max_length=255, pattern=r"^[^\x00-\x1f\x7f]*$")]

# Enteros que la base guarda como `integer`.
EnteroPositivo = Annotated[int, Field(ge=1, le=2147483647)]


def entero_desde_texto(valor: Any) -> Any:
    """Un `Literal` de enteros no acepta el texto de la query (`"42"`): se convierte antes de validar."""
    return int(valor) if isinstance(valor, str) and valor.isdecimal() else valor


@dataclass(frozen=True)
class LargoDocumentado:
    """Máximo (y mínimo) de un texto o de una lista de la respuesta: va a la spec, pero no se valida.

    `Field(max_length=...)` validaría cada fila al construir la respuesta, y un dato más largo (un nombre, un texto,
    una lista de respuestas) convertiría la página completa en un 500. Se usa sobre el tipo, no sobre el `| None`:
    `Annotated[str, LargoDocumentado(50)] | None`. Para los parámetros de entrada sí va `max_length`, que valida.
    """

    maximo: int
    minimo: int | None = None

    def __get_pydantic_json_schema__(self, core_schema: CoreSchema, handler: GetJsonSchemaHandler) -> JsonSchemaValue:
        schema = handler(core_schema)
        es_lista = schema.get("type") == "array"
        schema["maxItems" if es_lista else "maxLength"] = self.maximo
        if self.minimo is not None:
            schema["minItems" if es_lista else "minLength"] = self.minimo
        return schema


class ResponseModel(BaseModel):
    """Base de las respuestas: en la spec, todos los campos son requeridos (también los que pueden ser null)."""

    model_config = ConfigDict(json_schema_serialization_defaults_required=True)


class QueryModel(BaseModel):
    """Base de los parámetros de query: uno desconocido responde 422."""

    model_config = ConfigDict(extra="forbid")


class TipoRegistro(StrEnum):
    """Los tres tipos de registro, con la misma etiqueta que `tipo_procedimiento.descripcion` en los registros."""

    FUNCION_COMUN = "Procedimiento administrativo de función común"
    FUNCION_ESPECIFICA = "Procedimiento administrativo de función específica"
    OTRA_TRAMITACION = "Otra Tramitación"


class Orden(NamedTuple):
    campo: str
    descendente: bool


def sort_pattern(allowed: list[str]) -> str:
    """Patrón del parámetro `sort`: así la spec declara los valores válidos."""
    return "^-?(" + "|".join(re.escape(field) for field in allowed) + ")$"


def sort_max_length(allowed: list[str]) -> int:
    """Largo máximo de `sort`: el campo más largo más el `-`."""
    return max(len(campo) for campo in allowed) + 1


def parse_sort(sort: str) -> Orden:
    """`-campo` es descendente; `campo`, ascendente. El patrón ya validó que el campo existe."""
    return Orden(campo=sort.removeprefix("-"), descendente=sort.startswith("-"))


# El cursor lleva el valor del campo de orden de la última fila, así que su largo depende de los datos: el nombre de
# registro más largo de cpat_devel (489 caracteres, en /transacciones?sort=nombre) da un cursor de 822. 4096 deja
# margen para nombres de unos 1500 caracteres y sigue cabiendo holgado en una URL.
LARGO_MAX_CURSOR = 4096


class CursorQuery(QueryModel):
    """Parámetros de las colecciones paginadas por cursor."""

    limit: int = Field(100, ge=1, le=100, description="Filas por página (1 a 100).", examples=[100])
    cursor: str | None = Field(
        None,
        max_length=LARGO_MAX_CURSOR,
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
    next_cursor: Annotated[str, LargoDocumentado(LARGO_MAX_CURSOR)] | None = Field(
        description="Cursor de la página siguiente; null en la última.",
        examples=["eyJzb3J0Ijoi..."],
    )


class Links(ResponseModel):
    self: str = Field(
        description="Esta página (ruta y query, relativa).",
        examples=["/api/v1/instituciones/id/604/registros?limit=100"],
    )
    next: str | None = Field(
        description="Página siguiente (la misma query con el cursor nuevo); null en la última.",
        examples=["/api/v1/instituciones/id/604/registros?limit=100&cursor=eyJzb3J0Ijoi..."],
    )


class NivelInstitucion(StrEnum):
    MUNICIPALIDAD = "municipalidad"
    NIVEL_CENTRAL = "nivel_central"


class InstitucionResponse(ResponseModel):
    """La institución como la arman `cpat.v_registros` y `cpat.f_transacciones_api` (mismas llaves y orden)."""

    id: int | None = Field(description="Identificador de la institución.", examples=[604])
    codigo: Annotated[str, LargoDocumentado(50)] | None = Field(
        description="Código de la institución.", examples=["PE-SUP-00604"]
    )
    nombre: Annotated[str, LargoDocumentado(500)] | None = Field(
        description="Nombre de la institución.", examples=["Superintendencia de Educación Superior"]
    )
    nivel: NivelInstitucion | None = Field(description="`municipalidad` o `nivel_central`.", examples=["nivel_central"])
    codigo_ministerio: Annotated[str, LargoDocumentado(50)] | None = Field(
        description="Código del ministerio del que depende.", examples=["PE-MIN-00539"]
    )
    ministerio: Annotated[str, LargoDocumentado(500)] | None = Field(
        description="Ministerio del que depende.", examples=["Ministerio de Educación"]
    )


class ProblemError(ResponseModel):
    """Un parámetro con problema. Nunca incluye el valor que mandó el cliente."""

    parameter: Annotated[str, LargoDocumentado(100)] = Field(description="Nombre del parámetro.", examples=["anio"])
    message: Annotated[str, LargoDocumentado(500)] = Field(
        description="Qué está mal.", examples=["Debe estar entre 2024 y 2026"]
    )


class Problem(ResponseModel):
    """Error en formato Problem Details (RFC 9457): miembros estándar más `code`, `request_id` y `errors`.

    Solo documenta el contrato: el cuerpo lo arma `core.errors.problem_body` (un test verifica que coincidan).
    """

    type: Annotated[str, LargoDocumentado(200)] = Field(
        description="URN que identifica el tipo de error.",
        examples=["urn:cpat:public-api:problem:bad-request"],
    )
    title: Annotated[str, LargoDocumentado(200)] = Field(
        description="Resumen fijo del tipo de error.", examples=["Solicitud inválida"]
    )
    status: int = Field(ge=400, le=599, description="Código HTTP.", examples=[400])
    detail: Annotated[str, LargoDocumentado(1000)] = Field(
        description="Explicación de este caso.",
        examples=["No hay datos publicados para 2001"],
    )
    instance: Annotated[str, LargoDocumentado(2000)] = Field(
        description="Ruta de la solicitud, sin la query string.",
        examples=["/api/v1/instituciones/id/604/transacciones"],
    )
    code: Annotated[str, LargoDocumentado(50)] = Field(
        description="Código estable para programar contra él.", examples=["bad_request"]
    )
    request_id: Annotated[str, LargoDocumentado(128)] | None = Field(
        description="El mismo valor del header `X-Request-ID`: sirve para pedir soporte.",
        examples=["9f648571a7a84c8d9f090040637d3bc6"],
    )
    errors: Annotated[list[ProblemError], LargoDocumentado(100)] | None = Field(
        description="Detalle por parámetro, cuando aplica.",
        examples=[[{"parameter": "anio", "message": "Debe estar entre 2024 y 2026"}]],
    )
