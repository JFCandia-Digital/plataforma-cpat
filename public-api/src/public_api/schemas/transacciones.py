"""Contrato de GET /cpat/v1/transacciones: una fila por registro y canal (clave `id` + `canal`)."""

from collections.abc import Mapping
from enum import StrEnum
from typing import Annotated, Any, Literal, Self

from pydantic import BeforeValidator, Field

from public_api.schemas.common import (
    CursorMeta,
    CursorQuery,
    EnteroPositivo,
    InstitucionResponse,
    Links,
    NivelInstitucion,
    ResponseModel,
    TextoLibre,
    entero_desde_texto,
    sort_max_length,
    sort_pattern,
)

SORT_TRANSACCIONES = ["nombre_institucion", "nombre", "codigo", "canal", "total"]


class Canal(StrEnum):
    DIGITAL = "digital"
    PRESENCIAL = "presencial"
    TELEFONICO = "telefonico"


class VigenciaCanal(StrEnum):
    VIGENTE = "vigente"
    NO_VIGENTE = "no_vigente"


# 1 No informa transacciones, 2 Declara no tener información, 3 Sin demanda, 4 Informa transacciones.
IdEstadoTransaccion = Literal[1, 2, 3, 4]


class TransaccionesQuery(CursorQuery):
    anio: Annotated[int, Field(ge=2000, le=2100)] = Field(
        description="Año del reporte. Obligatorio. Se publican los años desde 2024 hasta el actual.", examples=[2025]
    )
    id: EnteroPositivo | None = Field(
        None, description="`id` de un registro (el mismo de /cpat/v1/registros): deja solo sus filas.", examples=[6]
    )
    codigo: TextoLibre | None = Field(
        None,
        description="Código de un registro: deja solo sus filas. Igualdad exacta sin distinguir mayúsculas ni "
        "espacios.",
        examples=["TR-SUP00604-00032"],
    )
    id_institucion: EnteroPositivo | None = Field(
        None, description="Identificador de la institución (`institucion.id`).", examples=[604]
    )
    codigo_institucion: TextoLibre | None = Field(
        None,
        description="Código de la institución (`institucion.codigo`). Igualdad exacta sin distinguir mayúsculas ni "
        "espacios.",
        examples=["PE-SUP-00604"],
    )
    nivel_institucion: NivelInstitucion | None = Field(
        None,
        description=(
            "Todas las instituciones de nivel central o todas las municipalidades. Obligatorio si no viene un "
            "registro (`id`, `codigo`) ni una institución (`id_institucion`, `codigo_institucion`); si vienen, se "
            "ignora."
        ),
        examples=["nivel_central"],
    )
    canal: Canal | None = Field(None, description="`digital`, `presencial` o `telefonico`.", examples=["digital"])
    vigencia_canal: VigenciaCanal | None = Field(
        None, description="Si el canal está vigente: `vigente` o `no_vigente`.", examples=["vigente"]
    )
    id_estado_transaccion: Annotated[IdEstadoTransaccion, BeforeValidator(entero_desde_texto)] | None = Field(
        None,
        description=(
            "Estado del reporte de transacciones (`estado_transaccion.id`): 1 No informa transacciones, 2 Declara "
            "no tener información, 3 Sin demanda, 4 Informa transacciones."
        ),
        examples=[4],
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
    mes: str = Field(max_length=10, description="Mes del año, de `enero` a `diciembre`.", examples=["enero"])
    cantidad: int | None = Field(
        description="Cantidad de transacciones; null si no hay dato o si se declaró sin información.", examples=[10]
    )


class EstadoTransaccionResponse(ResponseModel):
    id: int = Field(ge=1, le=4, description="1 a 4 (ver `id_estado_transaccion`).", examples=[4])
    estado: str = Field(max_length=200, description="Nombre del estado.", examples=["Informa transacciones"])


class TransaccionResponse(ResponseModel):
    institucion: InstitucionResponse = Field(description="Institución dueña del registro.")
    id: int = Field(description="`id` del registro (el mismo de /cpat/v1/registros).", examples=[6])
    codigo: str | None = Field(max_length=50, description="Código del registro.", examples=["TR-SUP00604-00032"])
    nombre: str | None = Field(max_length=5000, description="Nombre del registro.")
    canal: Canal | None = Field(description="Canal transaccional.", examples=["digital"])
    vigencia_canal: VigenciaCanal | None = Field(
        description="Si el canal está vigente: `vigente` o `no_vigente`.", examples=["vigente"]
    )
    meses: Annotated[list[MesResponse], Field(min_length=12, max_length=12)] = Field(
        description="Las transacciones de cada mes, de enero a diciembre."
    )
    total: int | None = Field(
        description="Total del año; null si no hay datos o si se declaró sin información.", examples=[120]
    )
    estado_transaccion: EstadoTransaccionResponse = Field(
        description="Estado del **reporte de transacciones** de la institución (no del registro)."
    )
    estado: str | None = Field(
        max_length=200, description="Estado del **registro** (como en /cpat/v1/registros).", examples=["Completado"]
    )

    @classmethod
    def from_row(cls, row: Mapping[str, Any]) -> Self:
        """La fila de la función ya tiene la forma de la respuesta."""
        return cls.model_validate({campo: row[campo] for campo in cls.model_fields})


class TransaccionesMeta(CursorMeta):
    anio: int = Field(description="Año del reporte.", examples=[2025])


class TransaccionesResponse(ResponseModel):
    data: Annotated[list[TransaccionResponse], Field(max_length=100)]
    meta: TransaccionesMeta
    links: Links
