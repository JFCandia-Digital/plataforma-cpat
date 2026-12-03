"""Contrato de /cpat/v1/registros, /cpat/v1/registros/{registro_id} y de los registros de una institución
(/cpat/v1/instituciones/codigo/{codigo_institucion}/registros y /cpat/v1/instituciones/id/{id_institucion}/registros).

Cada registro sale con la forma de `cpat.v_registros` (migraciones 0166 y 0168). Las respuestas del formulario van
en `nomina`; los ids de pregunta y de alternativa son los de /cpat/v1/preguntas-respuestas.
"""

from collections.abc import Mapping
from datetime import datetime
from enum import StrEnum
from typing import Annotated, Any, Literal, Self, get_args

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

SORT_REGISTROS = ["codigo", "id", "nombre_institucion", "fecha_creacion", "fecha_actualizacion"]
CAMPOS_FECHA = ("fecha_creacion", "fecha_actualizacion", "fecha_fin_vigencia")

# Las preguntas de `nomina.caracterizacion` que se pueden usar como filtro: las que tienen alternativas (no las de
# texto ni los selects de integración 64, 98 y 104). Que una no tenga respuestas no la saca: puede estar vacía.
IdPreguntaFiltrable = Literal[
    4, 6, 8, 11, 15, 18, 19, 23, 27, 28, 29, 32, 33, 34, 35, 42, 59, 63, 100, 101, 102, 103, 105, 106, 107, 109, 110
]
PREGUNTAS_FILTRABLES: tuple[int, ...] = get_args(IdPreguntaFiltrable)


class CodigoTipoRegistro(StrEnum):
    PA = "PA"
    PT = "PT"
    TR = "TR"


class Vigencia(StrEnum):
    VIGENTE = "vigente"
    NO_VIGENTE = "no_vigente"


def campo_sort() -> Any:
    return Field(
        "codigo",
        pattern=sort_pattern(SORT_REGISTROS),
        max_length=sort_max_length(SORT_REGISTROS),
        description="Orden por un campo; con `-` delante es descendente. Los null van al final y el desempate es `id`.",
        examples=["-fecha_actualizacion"],
    )


class FiltrosDeRegistro(CursorQuery):
    """Los filtros que comparten todas las rutas de registros."""

    id: EnteroPositivo | None = Field(None, description="Identificador numérico del registro.", examples=[6])
    codigo: TextoLibre | None = Field(
        None,
        description="Código del registro. Igualdad exacta sin distinguir mayúsculas ni espacios.",
        examples=["TR-SUP00604-00032"],
    )
    tipo_id: CodigoTipoRegistro | None = Field(
        None, description="Código del tipo (`tipo_procedimiento.id`): PA, PT o TR.", examples=["TR"]
    )
    id_pregunta: Annotated[IdPreguntaFiltrable, BeforeValidator(entero_desde_texto)] | None = Field(
        None,
        description=(
            "Deja los registros que respondieron esta pregunta de `nomina.caracterizacion`. Solo las preguntas con "
            "alternativas (los ids están en /cpat/v1/preguntas-respuestas). Con `id_alternativa`, que la hayan "
            "respondido con esa alternativa."
        ),
        examples=[42],
    )
    id_alternativa: EnteroPositivo | None = Field(
        None,
        description=(
            "Deja los registros que eligieron esta alternativa (`nomina.caracterizacion[].alternativas[]."
            "id_alternativa`). Sin `id_pregunta`, la busca en todas las preguntas que se pueden filtrar."
        ),
        examples=[140],
    )


class RegistrosQuery(FiltrosDeRegistro):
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
        None, description="`municipalidad` o `nivel_central` (`institucion.nivel`).", examples=["municipalidad"]
    )
    sort: str = campo_sort()


class RegistrosDeInstitucionQuery(FiltrosDeRegistro):
    """Sin los filtros de institución: la institución ya viene en la ruta."""

    sort: str = campo_sort()


class TipoProcedimientoResponse(ResponseModel):
    id: str | None = Field(max_length=10, description="Código del tipo: PA, PT o TR.", examples=["TR"])
    descripcion: str | None = Field(
        max_length=200,
        description="Etiqueta del tipo; null si el código no es uno de los tres.",
        examples=["Otra Tramitación"],
    )


class AlternativaNomina(ResponseModel):
    id_alternativa: int | None = Field(
        description="Identificador de la alternativa; null en las preguntas de texto.", examples=[140]
    )
    alternativa: str | None = Field(
        max_length=50000,
        description="La alternativa elegida o, en las preguntas de texto, lo que se escribió.",
        examples=["Sí"],
    )


class RespuestaNomina(ResponseModel):
    id_pregunta: int = Field(description="Identificador de la pregunta.", examples=[42])
    pregunta: str | None = Field(max_length=1000, description="Texto de la pregunta.", examples=["Documentos"])
    alternativas: Annotated[list[AlternativaNomina], Field(max_length=100)] = Field(
        description="Lo respondido: una o más alternativas."
    )


class BloqueNomina(ResponseModel):
    respuestas: Annotated[list[RespuestaNomina], Field(max_length=50)] = Field(
        description="Las respuestas de un elemento del grupo (por ejemplo, un documento requerido)."
    )


class NominaResponse(ResponseModel):
    caracterizacion: Annotated[list[RespuestaNomina], Field(max_length=200)] = Field(
        description="Las respuestas de caracterización del registro."
    )
    notificaciones: Annotated[list[BloqueNomina], Field(max_length=100)] | None = Field(
        description="Etapas de notificación; null si no tiene."
    )
    interop: Annotated[list[BloqueNomina], Field(max_length=100)] | None = Field(
        description="Datos y documentos requeridos (interoperabilidad); null si no tiene."
    )
    marco_normativo: Annotated[list[BloqueNomina], Field(max_length=100)] | None = Field(
        description="Otras fuentes normativas; null si no tiene."
    )


class RegistroResponse(ResponseModel):
    id: int = Field(description="Identificador numérico del registro.", examples=[6])
    codigo: str | None = Field(max_length=50, description="Código del registro.", examples=["TR-SUP00604-00032"])
    tipo_procedimiento: TipoProcedimientoResponse = Field(description="Tipo del registro.")
    id_codificador: int | None = Field(description="Identificador en el codificador; null si no tiene.")
    institucion: InstitucionResponse = Field(description="Institución dueña del registro.")
    nomina: NominaResponse = Field(description="Las respuestas del formulario, agrupadas.")
    fecha_creacion: datetime | None = Field(
        description="Cuándo se creó el registro, en ISO 8601 con la zona de Chile.",
        examples=["2023-11-10T15:39:20-03:00"],
    )
    fecha_actualizacion: datetime | None = Field(
        description="Última actualización del registro, en ISO 8601 con la zona de Chile.",
        examples=["2024-12-11T15:58:28-03:00"],
    )
    vigencia: Vigencia | None = Field(description="`vigente` o `no_vigente`.", examples=["vigente"])
    fecha_fin_vigencia: datetime | None = Field(
        description=(
            "Desde cuándo el registro dejó de estar vigente, en ISO 8601 con la zona de Chile; null si sigue vigente."
        )
    )
    estado: str | None = Field(
        max_length=50, description="Estado del registro en el catálogo.", examples=["Completado"]
    )

    @classmethod
    def from_row(cls, row: Mapping[str, Any]) -> Self:
        """Las fechas vienen como texto ISO 8601 con el offset de Chile: se leen tal cual."""
        valores = {campo: row[campo] for campo in cls.model_fields}
        for campo in CAMPOS_FECHA:
            valores[campo] = None if row[campo] is None else datetime.fromisoformat(row[campo])
        return cls.model_validate(valores)


class RegistrosResponse(ResponseModel):
    data: Annotated[list[RegistroResponse], Field(max_length=100)]
    meta: CursorMeta
    links: Links


class RegistroItemResponse(ResponseModel):
    data: RegistroResponse
