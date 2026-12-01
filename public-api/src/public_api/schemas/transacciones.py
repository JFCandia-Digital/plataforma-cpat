"""Contrato de GET /cpat/v1/transacciones."""

import re
from collections.abc import Mapping
from enum import StrEnum
from typing import Annotated, Any, Literal, Self

from pydantic import Field

from public_api.schemas.common import (
    CursorMeta,
    CursorQuery,
    EnteroPositivo,
    InstitucionResponse,
    Links,
    ResponseModel,
    TextoLibre,
    sort_max_length,
    sort_pattern,
)

SORT_TRANSACCIONES = ["nombre_institucion", "nombre", "codigo", "canal", "total"]
MESES = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)
SIN_INFORMACION = "Sin información"


class VigenciaCanal(StrEnum):
    VIGENTE = "Vigente"
    NO_VIGENTE = "No vigente"


def texto_filtro(descripcion: str) -> Any:
    return Field(None, description=descripcion + " Igualdad exacta sin distinguir mayúsculas ni espacios.")


class TransaccionesQuery(CursorQuery):
    anio: Annotated[int, Field(ge=2000, le=2100)] = Field(
        description="Año del reporte. Obligatorio. Se publican los años desde 2024 hasta el actual.", examples=[2025]
    )
    tipo_institucion: Literal["Nivel central", "Municipalidad"] | None = Field(
        None,
        description=(
            "Reporte de todas las instituciones de nivel central o de todas las municipalidades. Obligatorio si no "
            "viene una institución (`codigo_institucion`, `nombre_institucion`) ni un registro (`id`, `codigo`); "
            "si vienen, se ignora."
        ),
        examples=["Nivel central"],
    )
    codigo_institucion: TextoLibre | None = texto_filtro("Código de la institución: deja solo sus registros.")
    nombre_institucion: TextoLibre | None = texto_filtro(
        "Nombre de la institución. Si coincide con más de una, responde 400: usa `codigo_institucion`."
    )
    id: EnteroPositivo | None = Field(
        None, description="`id` de un registro (el mismo de /cpat/v1/registros): deja solo sus filas.", examples=[123]
    )
    codigo: TextoLibre | None = texto_filtro("Código de un registro: deja solo sus filas.")
    nombre: TextoLibre | None = texto_filtro(
        "Nombre del registro, como filtro sobre el resultado. **No identifica un registro** (hay nombres repetidos "
        "dentro y entre instituciones), así que necesita además una institución, un registro o `tipo_institucion`."
    )
    estado: TextoLibre | None = texto_filtro("Estado del registro.")
    canal: TextoLibre | None = texto_filtro("Canal transaccional.")
    vigencia_canal: VigenciaCanal | None = Field(None, description="`Vigente` o `No vigente`.", examples=["Vigente"])
    sort: str = Field(
        "nombre_institucion",
        pattern=sort_pattern(SORT_TRANSACCIONES),
        max_length=sort_max_length(SORT_TRANSACCIONES),
        description=(
            "Orden por un campo; con `-` delante es descendente. `total` se ordena como número. Los null van al "
            "final y el desempate es `id` y luego `canal`."
        ),
        examples=["-total"],
    )


class CantidadResponse(ResponseModel):
    cantidad: int | None = Field(description="Cantidad de transacciones; null si no hay dato.", examples=[120])
    sin_informacion: bool = Field(
        description="`true` si la institución declaró no tener información para ese período.", examples=[False]
    )

    @classmethod
    def from_db(cls, valor: str | None) -> Self:
        """La función devuelve texto: un número, 'Sin información' o NULL. Cualquier otra cosa es un error."""
        if valor is None:
            return cls(cantidad=None, sin_informacion=False)
        if valor == SIN_INFORMACION:
            return cls(cantidad=None, sin_informacion=True)
        if re.fullmatch(r"\d+", valor):
            return cls(cantidad=int(valor), sin_informacion=False)
        raise ValueError(f"valor de transacciones inesperado: {valor!r}")


class MesResponse(ResponseModel):
    mes: str = Field(max_length=10, description="Mes del año, de `enero` a `diciembre`.", examples=["enero"])
    cantidad: int | None = Field(description="Cantidad de transacciones; null si no hay dato.", examples=[10])
    sin_informacion: bool = Field(
        description="`true` si la institución declaró no tener información para ese mes.", examples=[False]
    )


class TransaccionResponse(ResponseModel):
    anio: int = Field(description="Año del reporte.", examples=[2025])
    institucion: InstitucionResponse = Field(description="Institución dueña del registro.")
    estado: str | None = Field(
        max_length=200, description="Estado del **registro** (como en /cpat/v1/registros).", examples=["Completado"]
    )
    id: int = Field(description="`id` del registro (el mismo de /cpat/v1/registros).", examples=[123])
    codigo: str | None = Field(max_length=50, description="Código del registro.", examples=["PT-MUN00219-00002"])
    nombre: str | None = Field(max_length=5000, description="Nombre del registro.")
    vigencia_canal: str | None = Field(
        max_length=50, description="Si el canal está vigente: `Vigente` o `No vigente`.", examples=["Vigente"]
    )
    canal: str | None = Field(max_length=50, description="Canal transaccional.", examples=["Canal presencial"])
    meses: Annotated[list[MesResponse], Field(min_length=12, max_length=12)] = Field(
        description="Las transacciones de cada mes, de enero a diciembre."
    )
    total: CantidadResponse = Field(description="Total del año.")
    estado_transaccion: str | None = Field(
        max_length=200,
        description="Estado del **reporte de transacciones** de la institución (no del registro).",
        examples=["Informa transacciones"],
    )

    @classmethod
    def from_row(cls, row: Mapping[str, Any], anio: int) -> Self:
        return cls(
            anio=anio,
            institucion=InstitucionResponse.model_validate(row["institucion"]),
            estado=row["estado"],
            id=row["id"],
            codigo=row["codigo"],
            nombre=row["nombre"],
            vigencia_canal=row["vigencia_canal"],
            canal=row["canal"],
            meses=[MesResponse(mes=mes, **CantidadResponse.from_db(row[mes]).model_dump()) for mes in MESES],
            total=CantidadResponse.from_db(row["total"]),
            estado_transaccion=row["estado_transaccion"],
        )


class TransaccionesResponse(ResponseModel):
    data: Annotated[list[TransaccionResponse], Field(max_length=100)]
    meta: CursorMeta
    links: Links
