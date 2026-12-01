"""Contrato de /cpat/v1/registros, /cpat/v1/registros/{registro_id} y /cpat/v1/instituciones/{codigo}/registros.

Las descripciones de las respuestas del formulario salen de `cpat.preguntas.descripcion_api` (o de `pregunta`
si es null), buscando por `llave_api`. Le hablan a quien llena el formulario: se usan tal cual.
"""

from collections.abc import Mapping
from datetime import datetime
from enum import StrEnum
from typing import Annotated, Any, Self
from zoneinfo import ZoneInfo

from pydantic import Field

from public_api.schemas.common import (
    CursorMeta,
    CursorQuery,
    EnteroPositivo,
    InstitucionResponse,
    Links,
    ResponseModel,
    TextoLibre,
    TipoRegistro,
    sort_max_length,
    sort_pattern,
)

SORT_REGISTROS = ["codigo", "id", "nombre", "nombre_institucion", "fecha_creacion", "fecha_actualizacion"]
CAMPOS_FECHA = ("fecha_creacion", "fecha_actualizacion", "fecha_fin_vigencia")


class CodigoTipoRegistro(StrEnum):
    PA = "PA"
    PT = "PT"
    TR = "TR"


class Vigencia(StrEnum):
    VIGENTE = "Vigente"
    NO_VIGENTE = "No Vigente"


# Grupos (otras fuentes, documentos): lista de elementos; cada elemento, lista de objetos de una sola llave.
# No se combinan en un objeto: dentro de un elemento una llave puede repetirse y se perderían datos.
Grupo = Annotated[
    list[Annotated[list[dict[str, Annotated[str, Field(max_length=5000)] | None]], Field(max_length=50)]],
    Field(max_length=100),
]


def texto_filtro(descripcion: str) -> Any:
    return Field(None, description=descripcion + " Igualdad exacta sin distinguir mayúsculas ni espacios.")


class RegistrosQuery(CursorQuery):
    # Datos del registro
    id: EnteroPositivo | None = Field(None, description="Identificador numérico del registro.", examples=[123])
    codigo: TextoLibre | None = texto_filtro("Código del registro.")
    nombre: TextoLibre | None = texto_filtro("Nombre del registro.")
    tipo_id: CodigoTipoRegistro | None = Field(
        None, description="Código del tipo (`tipo_procedimiento.id`): PA, PT o TR.", examples=["TR"]
    )
    tipo_descripcion: TipoRegistro | None = Field(
        None, description="Etiqueta del tipo (`tipo_procedimiento.descripcion`).", examples=["Otra Tramitación"]
    )
    estado: TextoLibre | None = texto_filtro("Estado del registro.")
    vigencia: Vigencia | None = Field(None, description="`Vigente` o `No Vigente`.", examples=["Vigente"])
    usa_notificador_estado: TextoLibre | None = texto_filtro("`Sí` si usa el Notificador del Estado.")
    # Respuestas del formulario: las que /cpat/v1/preguntas-respuestas marca con permite_busqueda = "Sí"
    requiere_otras_fuentes: TextoLibre | None = texto_filtro("Respuesta de la pregunta 11.")
    pago_asociado: TextoLibre | None = texto_filtro("Respuesta de la pregunta 15.")
    tipo_usuario: TextoLibre | None = texto_filtro("Respuesta de la pregunta 18.")
    nivel_digitalizacion: TextoLibre | None = texto_filtro("Respuesta de la pregunta 23.")
    tipo_expediente: TextoLibre | None = texto_filtro("Respuesta de la pregunta 28.")
    interesados_acceden_expediente: TextoLibre | None = texto_filtro("Respuesta de la pregunta 29.")
    firma_electronica: TextoLibre | None = texto_filtro("Respuesta de la pregunta 34.")
    practica_notificaciones: TextoLibre | None = texto_filtro("Respuesta de la pregunta 35.")
    requiere_documentos: TextoLibre | None = texto_filtro("Respuesta de la pregunta 42.")
    medio_comunicaciones_oficiales: TextoLibre | None = texto_filtro("Respuesta de la pregunta 101.")
    ingreso_solicitudes: TextoLibre | None = texto_filtro("Respuesta de la pregunta 107.")
    sort: str = Field(
        "codigo",
        pattern=sort_pattern(SORT_REGISTROS),
        max_length=sort_max_length(SORT_REGISTROS),
        description="Orden por un campo; con `-` delante es descendente. Los null van al final y el desempate es `id`.",
        examples=["-fecha_actualizacion"],
    )


class TipoProcedimientoResponse(ResponseModel):
    id: str | None = Field(max_length=10, description="Código del tipo: PA, PT o TR.", examples=["TR"])
    descripcion: str | None = Field(
        max_length=200,
        description="Etiqueta del tipo; null si el código no es uno de los tres.",
        examples=["Otra Tramitación"],
    )


class EtapaNotificacion(ResponseModel):
    etapa: str | None = Field(max_length=500, description="Etapa del registro.", examples=["Etapa de inicio"])
    medio: str | None = Field(max_length=500, description="Medio por el que se notifica.", examples=["Ambos medios"])


def fecha_con_zona(texto: str | None, zona: ZoneInfo) -> datetime | None:
    """La vista trae `YYYY-MM-DD HH:MM:SS` sin zona: es hora de Chile."""
    return None if texto is None else datetime.fromisoformat(texto).replace(tzinfo=zona)


class RegistroResponse(ResponseModel):
    institucion: InstitucionResponse = Field(description="Institución dueña del registro.")
    id: int = Field(
        description="Identificador numérico del registro; se usa en /cpat/v1/registros/{registro_id}.", examples=[123]
    )
    codigo: str = Field(max_length=50, description="Código público del registro.", examples=["PA-MUN-00230-00001"])
    nombre: str | None = Field(max_length=5000, description="Nombre del procedimiento o tramitación.")
    tipo_procedimiento: TipoProcedimientoResponse = Field(
        description="Tipo del registro. Se filtra con `tipo_id` y `tipo_descripcion`."
    )
    soporte_electronico: str | None = Field(
        max_length=10, description="`Sí` si el registro tiene soporte electrónico.", examples=["Sí"]
    )
    descripcion: str | None = Field(max_length=50000, description="Descripción del registro.")
    area_responsable: str | None = Field(
        max_length=5000,
        description=(
            "Área o dependencia interna a la cual pertenece el registro. En caso de que el registro interactúe "
            "con más de un área seleccione aquella responsable jerárquicamente."
        ),
    )
    cargo_responsable: str | None = Field(
        max_length=5000,
        description=(
            'Cargo de la o él funcionario responsable de la tramitación del registro. Por ejemplo "Asesor(a) de'
            ' Políticas y Estudios".'
        ),
    )
    tipo_inicio: str | None = Field(
        max_length=5000,
        description=(
            "Acto que inicia el procedimiento administrativo de funciones comunes o específica, los que podrán "
            "iniciar de oficio o a solicitud de parte interesada."
        ),
    )
    acto_inicio: str | None = Field(
        max_length=50000,
        description=(
            'Indique el acto de inicio de este registro. Por ejemplo solicitud de oficio "Solicitud formal de '
            'autoridad para iniciar proceso de investigación sumaria" y solicitud de parte "Solicitud de '
            'interesado(a) a postulación Fondo Concursable Transformación Digital".'
        ),
    )
    acto_termino: str | None = Field(
        max_length=50000,
        description=(
            'Indique el nombre del acto administrativo de término de este registro. Por ejemplo "Resolución que'
            ' adjudica Fondo Concursable sobre Transformación Digital".'
        ),
    )
    producto_institucional: str | None = Field(
        max_length=5000,
        description=(
            "Los productos son los bienes y/o servicios que pueden ser entregados a las personas en el "
            "ejercicio del mandato institucional. Seleccione el producto que mejor se adecúa a este registro."
        ),
    )
    numero_ley: str | None = Field(
        max_length=5000, description="Indique el número de la Ley de la cual emana o se origina este registro."
    )
    url_ley: str | None = Field(
        max_length=5000, description="URL de la Ley en LeyChile (Biblioteca del Congreso Nacional de Chile)"
    )
    requiere_otras_fuentes: str | None = Field(
        max_length=10,
        description=(
            "Indica si el registro declara otras fuentes normativas además de la ley: `Sí`, `No`, o null si la "
            "pregunta no se respondió (null no equivale a `No`). El detalle está en `otras_fuentes_normativas`."
        ),
        examples=["Sí"],
    )
    otras_fuentes_normativas: Grupo | None = Field(
        description=(
            "Otras fuentes normativas que declaró la institución. Solo viene cuando `requiere_otras_fuentes` es `Sí` "
            "(con `No` o null es null), y puede ser null aunque sea `Sí` si el registro no completó el detalle. "
            "Es una lista de fuentes; cada fuente es una lista de objetos de una sola llave: `tipo`, `nombre` y `url`."
        ),
        examples=[
            [
                [
                    {"tipo": "Ley"},
                    {"nombre": "Orgánica Constitucional de Municipalidades"},
                    {"url": "https://bcn.cl/2f796"},
                ]
            ]
        ],
    )
    pago_asociado: str | None = Field(
        max_length=5000, description="Costo o tarifa que debe ser pagado por la o el usuario."
    )
    tipo_usuario: str | None = Field(
        max_length=5000,
        description=(
            "Identifique el tipo de usuario que realiza esta solicitud. Considerar que, si bien los Órganos de "
            "la Administración del Estado son personas jurídicas, se preguntan por separado para conocer con "
            "exactitud cuando la solicitud sólo esté disponible para instituciones públicas y no para otros "
            "usuarios."
        ),
    )
    segmento_usuarios: str | None = Field(
        max_length=5000,
        description=(
            "Seleccione el segmento al cual se encuentra orientado este registro. En caso de no encontrarse "
            'dirigido a un grupo específico de usuarios(as) deberá seleccionar la alternativa "No aplica".'
        ),
    )
    disponibilidad: str | None = Field(
        max_length=5000,
        description=(
            "Indique si se este registro se encuentra disponible permanentemente para su realización o si sólo "
            "puede ser realizado durante períodos de tiempo determinados."
        ),
    )
    nivel_digitalizacion: str | None = Field(
        max_length=5000,
        description=(
            "Escala de 0 a 5 que permite clasificar cada registro, según disponga o no de soporte electrónico. "
            "En esta escala el nivel 4 sólo aplica a procedimientos administrativos de función específica y "
            "otras tramitaciones."
        ),
    )
    fecha_digitalizacion: str | None = Field(
        max_length=5000,
        description="Fecha de digitalización, como texto libre (sale tal cual la registró la institución).",
    )
    ingreso_solicitudes: str | None = Field(
        max_length=5000,
        description=(
            "El Decreto con Fuerza de Ley N° 1 de 2020 del Ministerio Secretaría General de la Presidencia "
            "determinó la aplicación gradual de la Ley de Transformación Digital en base a 7 fases "
            "obligatorias, una de ellas indica que el ingreso de las solicitudes debe realizarse por medios "
            "electrónicos. En base a lo anterior, indique la opción que más se ajusta a este registro"
        ),
    )
    canales_transaccionales: Annotated[list[Annotated[str, Field(max_length=1000)]], Field(max_length=100)] | None = (
        Field(
            description=(
                "Medio a través del cuál se puede realizar la totalidad del procedimiento administrativo u "
                "otras tramitaciones, desde su inicio hasta la entrega de la respuesta final. Para estos "
                "canales se solicitarán transacciones."
            )
        )
    )
    tipo_expediente: str | None = Field(
        max_length=5000,
        description=(
            "Indique el estado actual del expediente asociado a este registro. El expediente es el registro "
            "íntegro de todas las actuaciones de un procedimiento administrativo, documentos, resoluciones, "
            "notificaciones y comunicaciones que deriven de éste."
        ),
    )
    interesados_acceden_expediente: str | None = Field(
        max_length=5000,
        description=(
            "De acuerdo al artículo 18 de la Ley N° 19.880, los(as) interesados(as) tendrán acceso permanente a"
            " los expedientes electrónicos, el cuál contendrá un registro de todas las actuaciones del "
            "procedimiento. Si dispone de un expediente electrónico, indique si los(as) interesados(as) pueden "
            'acceder a éste permanentemente. Si no dispone de expediente electrónico indicar la opción "No".'
        ),
    )
    caracteristicas_expediente: (
        Annotated[list[Annotated[str, Field(max_length=1000)]], Field(max_length=100)] | None
    ) = Field(description="Indique si el expediente electrónico considera los siguientes estándares según corresponda")
    url_tramite: str | None = Field(
        max_length=5000,
        description=(
            "Indique la URL de inicio para los procedimientos administrativos de función específica u otras "
            "tramitaciones. En el caso de una función común sin URL de inicio, indique la correspondiente a la "
            "plataforma preponderante."
        ),
    )
    url_ficha_chileatiende: str | None = Field(max_length=5000, description="URL de ficha ChileAtiende")
    cantidad_plataformas: str | None = Field(
        max_length=5000,
        description=(
            "Indique todas las plataformas electrónicas que apoyan la tramitación del registro, entendiendo "
            "como plataforma electrónica el software o conjunto de software, datos e infraestructura "
            "tecnológica que sustenta procesos o procedimientos."
        ),
    )
    alcance_plataformas: str | None = Field(
        max_length=5000,
        description=(
            "Respecto de las plataformas indicadas en la pregunta anterior, señale si ellas cubren todo el "
            "procedimiento administrativo o algunas etapas de éste."
        ),
    )
    origen_plataformas: Annotated[list[Annotated[str, Field(max_length=1000)]], Field(max_length=100)] | None = Field(
        description="Herramienta utilizada para disponer de este registro en soporte electrónico."
    )
    autenticacion_usuarios: Annotated[list[Annotated[str, Field(max_length=1000)]], Field(max_length=100)] | None = (
        Field(
            description=(
                "Método o conjunto de procesos electrónicos que sustentan la autenticación con un nivel de "
                "confianza determinado, lo anterior de acuerdo con la norma técnica de autenticación. Indique "
                "el o los mecanismos de autenticación que permite corroborar la identidad de la persona que "
                "realiza este registro."
            )
        )
    )
    autenticacion_funcionarios: str | None = Field(
        max_length=5000,
        description=(
            "Método o conjunto de procesos electrónicos que sustentan la autenticación con un nivel de "
            "confianza determinado para funcionarios."
        ),
    )
    firma_electronica: str | None = Field(
        max_length=5000,
        description=(
            "Definición de apoyo: La firma electrónica avanzada es aquella certificada por un prestador "
            "acreditado, que ha sido creada usando medios que el titular mantiene bajo su exclusivo control, de"
            " manera que se vincule únicamente al mismo y a los datos a los que se refiere (Ley N°19.799)."
        ),
    )
    practica_notificaciones: str | None = Field(
        max_length=5000,
        description=(
            "Indique si este registro requiere enviar notificaciones durante la tramitación, independiente si "
            "ellas se efectúan en papel o electrónicamente."
        ),
    )
    etapas_notificacion: Annotated[list[EtapaNotificacion], Field(max_length=20)] | None = Field(
        description="Etapas del registro en que se notifica y por qué medio."
    )
    usa_notificador_estado: str | None = Field(
        max_length=10,
        description="`Sí` si el registro informó transacciones por el Notificador del Estado; null si no.",
        examples=["Sí"],
    )
    requiere_documentos: str | None = Field(
        max_length=10,
        description=(
            "Indica si el registro requiere datos o documentos que están en poder de otros órganos del Estado: `Sí`, "
            "`No`, o null si la pregunta no se respondió (null no equivale a `No`). El detalle está en "
            "`documentos_requeridos`."
        ),
        examples=["Sí"],
    )
    documentos_requeridos: Grupo | None = Field(
        description=(
            "Datos y documentos que declaró la institución. Solo viene cuando `requiere_documentos` es `Sí` (con `No` "
            "o null es null), y puede ser null aunque sea `Sí` si el registro no completó el detalle. Es una lista de "
            "documentos; cada documento es una lista de objetos de una sola llave: `interopera`, "
            "`via_interoperabilidad`, `institucion_proveedora`, `servicio_web`, `dato_solicitado`, "
            "`tipo_informacion` y `documento`. Una llave puede repetirse dentro de un mismo documento, "
            "porque viene de preguntas distintas."
        ),
        examples=[
            [
                [
                    {"interopera": "No hay interoperabilidad, se solicita a sus usuarios(as)"},
                    {"documento": "Inicio de Actividades"},
                ]
            ]
        ],
    )
    requiere_documento_notarial: str | None = Field(
        max_length=5000, description="Señale si este registro requiere documentos notariales para su realización."
    )
    documento_notarial_nombre: str | None = Field(
        max_length=5000,
        description=(
            "Indique el nombre del documento notarial necesario para la realización de este registro, por "
            'ejemplo "escritura pública".'
        ),
    )
    medio_comunicaciones_oficiales: str | None = Field(
        max_length=5000,
        description=(
            "Si este registro considera el envío y recepción de comunicaciones oficiales, indique a través de "
            "qué medio éstas se efectúan."
        ),
    )
    fecha_creacion: datetime | None = Field(
        description="Cuándo se creó el registro, en ISO 8601 con la zona de Chile.",
        examples=["2024-10-24T18:07:19-03:00"],
    )
    fecha_actualizacion: datetime | None = Field(
        description="Última actualización del registro, en ISO 8601 con la zona de Chile.",
        examples=["2024-11-07T10:53:20-03:00"],
    )
    vigencia: Vigencia | None = Field(description="Si el registro está vigente.", examples=["Vigente"])
    fecha_fin_vigencia: datetime | None = Field(
        description=(
            "Desde cuándo el registro dejó de estar vigente, en ISO 8601 con la zona de Chile; null si sigue vigente."
        )
    )
    estado: str | None = Field(
        max_length=50, description="Estado del registro en el catálogo.", examples=["Completado"]
    )

    @classmethod
    def from_row(cls, row: Mapping[str, Any], zona: ZoneInfo) -> Self:
        valores = {campo: row[campo] for campo in cls.model_fields}
        for campo in CAMPOS_FECHA:
            valores[campo] = fecha_con_zona(row[campo], zona)
        return cls.model_validate(valores)


class RegistrosResponse(ResponseModel):
    data: Annotated[list[RegistroResponse], Field(max_length=100)]
    meta: CursorMeta
    links: Links


class RegistroItemResponse(ResponseModel):
    data: RegistroResponse
