"""Contrato de /api/v1/instituciones y /api/v1/instituciones/{id_institucion}.

Se publican las instituciones validadas por la autoridad (algún período en estado 4): las mismas cuyos registros y
transacciones publica la API. Los campos que comparte con `institucion` de los registros se llaman y se calculan igual.
"""

from collections.abc import Mapping
from typing import Annotated, Any, Self

from pydantic import Field

from public_api.schemas.common import (
    CursorMeta,
    CursorQuery,
    LargoDocumentado,
    Links,
    NivelInstitucion,
    ResponseModel,
    TextoLibre,
    sort_max_length,
    sort_pattern,
)
from public_api.schemas.registros import Vigencia

SORT_INSTITUCIONES = ["codigo", "id", "nombre"]


class InstitucionesQuery(CursorQuery):
    codigo: TextoLibre | None = Field(
        None,
        description="Código de la institución. Igualdad exacta sin distinguir mayúsculas ni espacios.",
        examples=["PE-SUP-00604"],
    )
    nivel: NivelInstitucion | None = Field(
        None, description="`municipalidad` o `nivel_central`.", examples=["nivel_central"]
    )
    vigencia: Vigencia | None = Field(None, description="`vigente` o `no_vigente`.", examples=["vigente"])
    codigo_ministerio: TextoLibre | None = Field(
        None,
        description="Código del ministerio del que depende. Igualdad exacta sin distinguir mayúsculas ni espacios.",
        examples=["PE-MIN-00539"],
    )
    sort: str = Field(
        "codigo",
        pattern=sort_pattern(SORT_INSTITUCIONES),
        max_length=sort_max_length(SORT_INSTITUCIONES),
        description="Orden por un campo; con `-` delante es descendente. Los null van al final y el desempate es `id`.",
        examples=["nombre"],
    )


class InstitucionCatalogoResponse(ResponseModel):
    """Una institución del catálogo: los campos de `institucion` en los registros, más `sigla` y `vigencia`."""

    id: int = Field(description="Identificador de la institución.", examples=[604])
    codigo: Annotated[str, LargoDocumentado(50)] = Field(
        description="Código de la institución.", examples=["PE-SUP-00604"]
    )
    nombre: Annotated[str, LargoDocumentado(500)] = Field(
        description="Nombre de la institución.", examples=["Superintendencia de Educación Superior"]
    )
    sigla: Annotated[str, LargoDocumentado(50)] | None = Field(
        description="Sigla de la institución; null si no tiene.", examples=["SES"]
    )
    nivel: NivelInstitucion = Field(description="`municipalidad` o `nivel_central`.", examples=["nivel_central"])
    codigo_ministerio: Annotated[str, LargoDocumentado(50)] | None = Field(
        description="Código del ministerio del que depende; null si no tiene.", examples=["PE-MIN-00539"]
    )
    ministerio: Annotated[str, LargoDocumentado(500)] | None = Field(
        description="Ministerio del que depende; null si no tiene.", examples=["Ministerio de Educación"]
    )
    vigencia: Vigencia = Field(description="`vigente` o `no_vigente`.", examples=["vigente"])

    @classmethod
    def from_row(cls, row: Mapping[str, Any]) -> Self:
        return cls.model_validate({campo: row[campo] for campo in cls.model_fields})


class InstitucionesResponse(ResponseModel):
    data: Annotated[list[InstitucionCatalogoResponse], LargoDocumentado(100)]
    meta: CursorMeta
    links: Links


class InstitucionItemResponse(ResponseModel):
    data: InstitucionCatalogoResponse
