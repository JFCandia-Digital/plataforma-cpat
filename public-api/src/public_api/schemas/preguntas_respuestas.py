"""Contrato de GET /cpat/v1/preguntas-respuestas."""

from collections.abc import Mapping
from typing import Annotated, Any, Literal, Self

from pydantic import Field

from public_api.schemas.common import (
    EnteroPositivo,
    QueryModel,
    ResponseModel,
    TextoLibre,
    TipoRegistro,
    sort_max_length,
    sort_pattern,
)

SORT_PREGUNTAS = ["secuencia", "id_pregunta", "llave_api", "seccion"]

# Qué tipos de registro ven cada pregunta, según `preguntas.aplicacion`. Es la misma regla que
# `filter_application_pregunta` del backend. NULL y '' cuentan como `pa_tramite` (los 3 tipos).
_TODOS = (TipoRegistro.FUNCION_COMUN, TipoRegistro.FUNCION_ESPECIFICA, TipoRegistro.OTRA_TRAMITACION)
TIPOS_REGISTRO_POR_APLICACION: dict[str, tuple[TipoRegistro, ...]] = {
    "solo_pa": (TipoRegistro.FUNCION_COMUN, TipoRegistro.FUNCION_ESPECIFICA),
    "solo_tramite": (TipoRegistro.FUNCION_ESPECIFICA, TipoRegistro.OTRA_TRAMITACION),
    "pa_tramite": _TODOS,
    "": _TODOS,
}


def tipos_registro(aplicacion: str | None) -> list[TipoRegistro]:
    """Traduce `aplicacion` a la lista de tipos; un valor desconocido no lo ve ningún tipo."""
    codigo = (aplicacion or "").strip().lower()
    return list(TIPOS_REGISTRO_POR_APLICACION.get(codigo, ()))


def aplicaciones_de(tipo: TipoRegistro) -> list[str]:
    """El inverso: los valores de `aplicacion` (ya normalizados) que ve un tipo. Incluye ''."""
    return [codigo for codigo, tipos in TIPOS_REGISTRO_POR_APLICACION.items() if tipo in tipos]


class PreguntasQuery(QueryModel):
    id_pregunta: EnteroPositivo | None = Field(None, description="Identificador de la pregunta.", examples=[15])
    llave_api: TextoLibre | None = Field(
        None,
        description=(
            "Nombre del campo en /cpat/v1/registros. Puede devolver más de una pregunta: "
            "las de `documentos_requeridos` comparten llave (`documento`, `institucion_proveedora`, `dato_solicitado`)."
        ),
        examples=["pago_asociado"],
    )
    seccion: TextoLibre | None = Field(None, description="Sección del formulario.", examples=["identificacion"])
    permite_busqueda: Literal["Sí", "No"] | None = Field(
        None,
        description="`Sí`: solo las preguntas cuya `llave_api` es un filtro de /cpat/v1/registros.",
        examples=["Sí"],
    )
    tipo_registro: TipoRegistro | None = Field(
        None,
        description=(
            "Recibe **un** tipo y deja las preguntas que ve ese tipo. "
            "En la respuesta, `tipo_registro` es una **lista** de tipos."
        ),
        examples=[TipoRegistro.OTRA_TRAMITACION],
    )
    q: TextoLibre | None = Field(
        None,
        description="Busca el texto dentro de la pregunta, sin distinguir mayúsculas. `%` y `_` se buscan tal cual.",
        examples=["pago"],
    )
    sort: str = Field(
        "secuencia",
        pattern=sort_pattern(SORT_PREGUNTAS),
        max_length=sort_max_length(SORT_PREGUNTAS),
        description="Orden por un campo; con `-` delante es descendente. Por defecto, el orden del formulario.",
        examples=["-llave_api"],
    )


class AlternativaResponse(ResponseModel):
    id_pregunta: int = Field(description="Pregunta a la que pertenece.", examples=[15])
    id_alternativa: int = Field(description="Identificador de la alternativa.", examples=[61])
    alternativa: str | None = Field(max_length=1000, description="Texto de la alternativa.", examples=["Sí"])
    descripcion: str | None = Field(
        max_length=5000,
        description="Explicación de la alternativa. Puede venir null si no tiene una cargada.",
        examples=[None],
    )


class PreguntaResponse(ResponseModel):
    id_pregunta: int = Field(description="Identificador de la pregunta.", examples=[15])
    pregunta: str | None = Field(max_length=1000, description="Texto de la pregunta en el formulario.")
    seccion: str | None = Field(max_length=200, description="Sección del formulario.", examples=["identificacion"])
    llave_api: str = Field(
        max_length=60, description="Nombre del campo en /cpat/v1/registros.", examples=["pago_asociado"]
    )
    descripcion: str | None = Field(
        max_length=5000, description="Explicación de la pregunta; null si no tiene una cargada."
    )
    permite_busqueda: Literal["Sí", "No"] = Field(
        description="`Sí` si `llave_api` es un filtro de /cpat/v1/registros.", examples=["Sí"]
    )
    tipo_registro: Annotated[list[TipoRegistro], Field(max_length=3)] = Field(
        description=(
            "Tipos de registro cuyo formulario incluye esta pregunta (mismos valores que "
            "`tipo_procedimiento.descripcion` en /cpat/v1/registros). Si un tipo no está, "
            "este campo viene en null en sus registros."
        ),
    )
    alternativas: Annotated[list[AlternativaResponse], Field(max_length=2000)] = Field(
        description="Alternativas de respuesta, en el orden del formulario. Vacía si la pregunta es de texto libre.",
    )

    @classmethod
    def from_row(cls, row: Mapping[str, Any]) -> Self:
        return cls(
            id_pregunta=row["id_pregunta"],
            pregunta=row["pregunta"],
            seccion=row["seccion"],
            llave_api=row["llave_api"],
            descripcion=row["descripcion_api"],
            permite_busqueda="Sí" if row["busqueda_api"] else "No",
            tipo_registro=tipos_registro(row["aplicacion"]),
            alternativas=[AlternativaResponse(**alternativa) for alternativa in row["alternativas"]],
        )


class TotalMeta(ResponseModel):
    total: int = Field(description="Cantidad de elementos en `data`.", examples=[54])


class PreguntasResponse(ResponseModel):
    data: Annotated[list[PreguntaResponse], Field(max_length=1000)]
    meta: TotalMeta
