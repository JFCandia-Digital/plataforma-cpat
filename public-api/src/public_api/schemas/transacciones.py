"""Contrato de las transacciones de una institución (/api/v1/instituciones/codigo/{codigo_institucion}/transacciones
y /api/v1/instituciones/id/{id_institucion}/transacciones): una fila por registro y canal (clave `id` + `canal`).
"""

from collections.abc import Mapping
from enum import StrEnum
from typing import Annotated, Any, Self

from pydantic import Field

from public_api.schemas.common import (
    CursorMeta,
    CursorQuery,
    EnteroPositivo,
    InstitucionResponse,
    LargoDocumentado,
    Links,
    ResponseModel,
    TextoLibre,
    sort_max_length,
    sort_pattern,
)
from public_api.schemas.registros import Vigencia

SORT_TRANSACCIONES = ["nombre_institucion", "nombre", "codigo", "canal", "total"]


class Canal(StrEnum):
    DIGITAL = "digital"
    PRESENCIAL = "presencial"
    TELEFONICO = "telefonico"


class VigenciaCanal(StrEnum):
    VIGENTE = "vigente"
    NO_VIGENTE = "no_vigente"


class TransaccionesQuery(CursorQuery):
    """Sin los filtros de institución: la institución ya viene en la ruta."""

    anio: Annotated[int, Field(ge=2000, le=2100)] = Field(
        description="Año del reporte. Obligatorio. Se publican los años desde 2024 hasta el actual.", examples=[2025]
    )
    id: EnteroPositivo | None = Field(
        None,
        description="`id` de un registro de la institución (el mismo de /api/v1/registros/{registro_id}): deja "
        "solo sus filas.",
        examples=[6],
    )
    codigo: TextoLibre | None = Field(
        None,
        description="Código de un registro de la institución: deja solo sus filas. Igualdad exacta sin distinguir "
        "mayúsculas ni espacios.",
        examples=["TR-SUP00604-00032"],
    )
    canal: Canal | None = Field(None, description="`digital`, `presencial` o `telefonico`.", examples=["digital"])
    vigencia_canal: VigenciaCanal | None = Field(
        None, description="Si el canal está vigente: `vigente` o `no_vigente`.", examples=["vigente"]
    )
    sort: str = Field(
        "nombre_institucion",
        pattern=sort_pattern(SORT_TRANSACCIONES),
        max_length=sort_max_length(SORT_TRANSACCIONES),
        description=(
            "Orden por un campo; con `-` delante es descendente. Los null van al final y el desempate es `id` y "
            "luego `canal`."
        ),
        examples=["-total"],
    )


class MesResponse(ResponseModel):
    mes: Annotated[str, LargoDocumentado(10)] = Field(
        description="Mes del año, de `enero` a `diciembre`.", examples=["enero"]
    )
    cantidad: int | None = Field(
        description="Cantidad de transacciones; null si no hay dato o si se declaró sin información.", examples=[10]
    )


class TransaccionResponse(ResponseModel):
    institucion: InstitucionResponse = Field(description="Institución dueña del registro.")
    id: int = Field(description="`id` del registro (el mismo de /api/v1/registros).", examples=[6])
    codigo: Annotated[str, LargoDocumentado(50)] | None = Field(
        description="Código del registro.", examples=["TR-SUP00604-00032"]
    )
    nombre: Annotated[str, LargoDocumentado(5000)] | None = Field(description="Nombre del registro.")
    canal: Canal | None = Field(description="Canal transaccional.", examples=["digital"])
    vigencia_canal: VigenciaCanal | None = Field(
        description="Si el canal está vigente: `vigente` o `no_vigente`.", examples=["vigente"]
    )
    meses: Annotated[list[MesResponse], LargoDocumentado(12, minimo=12)] = Field(
        description="Las transacciones de cada mes, de enero a diciembre."
    )
    total: int | None = Field(
        description="Total del año; null si no hay datos o si se declaró sin información.", examples=[120]
    )
    vigencia: Vigencia | None = Field(
        description="Si el **registro** está vigente: `vigente` o `no_vigente` (como en /api/v1/registros).",
        examples=["vigente"],
    )
    estado: Annotated[str, LargoDocumentado(200)] | None = Field(
        description="Estado del **registro** (como en /api/v1/registros).", examples=["Completado"]
    )

    @classmethod
    def from_row(cls, row: Mapping[str, Any]) -> Self:
        """La fila de la función ya tiene la forma de la respuesta."""
        return cls.model_validate({campo: row[campo] for campo in cls.model_fields})


class TransaccionesMeta(CursorMeta):
    anio: int = Field(description="Año del reporte.", examples=[2025])


class TransaccionesResponse(ResponseModel):
    data: Annotated[list[TransaccionResponse], LargoDocumentado(100)]
    meta: TransaccionesMeta
    links: Links
