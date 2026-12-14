"""Personalización de la spec OpenAPI: lo transversal que FastAPI no genera solo.

FastAPI arma la spec desde las rutas y los modelos. Aquí se le agrega lo que vale para todas las operaciones:
licencia, servidor, tags, headers de respuesta, el 304, los errores como Problem (RFC 9457) y el header
opcional `X-Client-Id`. Además se completan `format` y `maxLength` que Pydantic no pone.
"""

from typing import Any

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

from public_api.core.errors import PROBLEM_MEDIA_TYPE
from public_api.schemas.common import Problem

DESCRIPCION = (
    "API pública de solo lectura del Catálogo de Procedimientos Administrativos y Tramitaciones (CPAT). "
    "Sin autenticación. Los datos se publican bajo licencia CC BY 4.0; atribución sugerida: "
    '"Fuente: Catálogo de Procedimientos Administrativos y Tramitaciones (CPAT), Gobierno de Chile".'
)
# La licencia de los datos que entrega la API. El código va bajo Apache 2.0 (public-api/LICENSE).
LICENCIA = {"name": "CC BY 4.0", "url": "https://creativecommons.org/licenses/by/4.0/deed.es"}
# public-api/docs/terminos.md en la rama main del repositorio. El contacto apunta a la misma página.
TERMINOS = "https://github.com/digital-gob-cl/plataforma-cpat/blob/main/public-api/docs/terminos.md"
CONTACTO = {"name": "Equipo CPAT", "url": TERMINOS}
SERVIDORES = [
    {
        "url": "/",
        "description": "El mismo dominio desde el que se lee esta spec (staging o production).",
        "x-internal": False,
    }
]
TAGS = [
    {
        "name": "instituciones",
        "description": "Instituciones del catálogo: las validadas por la autoridad, cuyos registros publica la API.",
    },
    {
        "name": "registros",
        "description": "Registros del catálogo (procedimientos y tramitaciones) con sus respuestas al formulario.",
    },
    {"name": "transacciones", "description": "Transacciones de cada registro por canal y por mes en un año."},
    {
        "name": "preguntas-respuestas",
        "description": "Preguntas del formulario y sus alternativas: explican los campos y filtros de registros.",
    },
]


def entero(descripcion: str) -> dict[str, Any]:
    return {"description": descripcion, "schema": {"type": "integer", "format": "int32", "minimum": 0}}


def texto(descripcion: str, max_length: int) -> dict[str, Any]:
    return {"description": descripcion, "schema": {"type": "string", "maxLength": max_length}}


HEADERS = {
    "X-Request-ID": texto("Identificador de la solicitud; el mismo que `request_id` en los errores.", 128),
    "RateLimit-Limit": entero("Solicitudes permitidas por ventana (por IP)."),
    "RateLimit-Remaining": entero("Solicitudes que quedan en la ventana actual."),
    "RateLimit-Reset": entero("Segundos hasta que se libera cupo."),
    "Retry-After": entero("Segundos que conviene esperar antes de reintentar."),
    "ETag": texto('Validador débil (`W/"…"`) de esta respuesta; se reenvía en `If-None-Match`.', 64),
    "Last-Modified": texto("Fecha HTTP de la última modificación de los datos; se reenvía en `If-Modified-Since`.", 35),
    "Cache-Control": texto("`public, max-age=…` en respuestas con datos; `no-store` en errores.", 64),
    "Access-Control-Allow-Origin": texto("Solo cuando la solicitud viene de un origen permitido (CORS).", 200),
}
HEADERS_COMUNES = ["X-Request-ID", "RateLimit-Limit", "RateLimit-Remaining", "RateLimit-Reset"]
HEADERS_EXITO = [*HEADERS_COMUNES, "ETag", "Last-Modified", "Cache-Control", "Access-Control-Allow-Origin"]

X_CLIENT_ID = {
    "name": "X-Client-Id",
    "in": "header",
    "required": False,
    "description": (
        "Opcional: identifica a tu aplicación en los logs y métricas, para poder ayudarte. No es autenticación: no da "
        "acceso ni cambia el límite de solicitudes. Formato: de 3 a 64 letras sin tilde, números, `.`, `_` o `-` "
        "(`^[A-Za-z0-9._-]{3,64}$`). Un valor con otro formato o más largo no da error: se registra como `invalid`."
    ),
    # Sin `pattern` ni `maxLength`: la API acepta cualquier valor (no lo rechaza), y la spec tiene que decir eso.
    # Spectral tiene una excepción para este schema en .spectral.yaml.
    "schema": {"type": "string"},
    "example": "mi-aplicacion",
}

ERRORES = {
    "400": "Solicitud inválida (por ejemplo, un cursor que no corresponde a la consulta).",
    "404": "Recurso no encontrado.",
    "422": "Parámetros inválidos.",
    "429": "Se superó el límite de solicitudes por IP.",
    "500": "Error inesperado.",
    "503": "Servicio no disponible: base de datos, o la solicitud superó el tope de tiempo.",
}
CON_RETRY_AFTER = {"429", "503"}

# Enteros que pueden pasar de 2^31: los totales, las cantidades de transacciones y `id_codificador` (bigint).
ENTEROS_64 = {"total", "cantidad", "id_codificador"}
MAXIMO_ENTERO = {"int32": 2**31 - 1, "int64": 2**63 - 1}
MAX_LENGTH_FECHAS = {"date": 10, "date-time": 35}
# Los links son la ruta con la query (cursor incluido). Cota holgada: los filtros de texto (hasta 255 caracteres, que
# en la URL pueden ocupar 9 cada uno: UTF-8 de 3 bytes con %XX), más el cursor (hasta 4096, LARGO_MAX_CURSOR) y el
# resto de parámetros.
MAX_LENGTH_LINKS = 65536


def configurar_openapi(app: FastAPI) -> None:
    """Reemplaza `app.openapi`: la spec se arma una vez y queda guardada en `app.openapi_schema`."""

    def openapi() -> dict[str, Any]:
        if app.openapi_schema is None:
            app.openapi_schema = construir_spec(app)
        return app.openapi_schema

    app.openapi = openapi  # type: ignore[method-assign]


def construir_spec(app: FastAPI) -> dict[str, Any]:
    spec = get_openapi(
        title=app.title,
        version=app.version,
        description=DESCRIPCION,
        routes=app.routes,
        tags=TAGS,
        servers=SERVIDORES,
        terms_of_service=TERMINOS,
        license_info=LICENCIA,
        contact=CONTACTO,
    )
    componentes = spec.setdefault("components", {})
    schemas = componentes.setdefault("schemas", {})
    # El 422 que FastAPI documenta por defecto (application/json) se reemplaza por Problem.
    schemas.pop("HTTPValidationError", None)
    schemas.pop("ValidationError", None)
    schemas.update(schemas_de_problem())
    componentes["headers"] = HEADERS
    componentes["parameters"] = {"X-Client-Id": X_CLIENT_ID}

    for operaciones in spec["paths"].values():
        for operacion in operaciones.values():
            completar_operacion(operacion)

    completar_formatos(spec)
    return spec


def schemas_de_problem() -> dict[str, Any]:
    """`Problem` y `ProblemError` como componentes, con `$ref` entre ellos."""
    schema = Problem.model_json_schema(ref_template="#/components/schemas/{model}", mode="serialization")
    definiciones: dict[str, Any] = schema.pop("$defs", {})
    return {**definiciones, "Problem": schema}


def refs_a_headers(nombres: list[str]) -> dict[str, Any]:
    return {nombre: {"$ref": f"#/components/headers/{nombre}"} for nombre in nombres}


def completar_operacion(operacion: dict[str, Any]) -> None:
    operacion.setdefault("parameters", []).append({"$ref": "#/components/parameters/X-Client-Id"})
    respuestas = operacion["responses"]
    respuestas["200"]["headers"] = refs_a_headers(HEADERS_EXITO)
    respuestas["304"] = {
        "description": "No cambió desde la respuesta que el cliente ya tiene (`If-None-Match` o `If-Modified-Since`).",
        "headers": refs_a_headers(HEADERS_EXITO),
    }
    for status, descripcion in ERRORES.items():
        headers = [*HEADERS_COMUNES, "Cache-Control", "Access-Control-Allow-Origin"]
        if status in CON_RETRY_AFTER:
            headers.append("Retry-After")
        respuestas[status] = {
            "description": descripcion,
            "headers": refs_a_headers(headers),
            "content": {PROBLEM_MEDIA_TYPE: {"schema": {"$ref": "#/components/schemas/Problem"}}},
        }


def completar_formatos(nodo: Any, nombre: str | None = None) -> None:
    """`format` y rango en los enteros, y `maxLength` en las fechas y los links, en toda la spec.

    OWASP API4 pide que todo entero tenga mínimo y máximo, y todo texto un largo máximo. Los enteros de la API
    (ids, conteos, años, cantidades) nunca son negativos; el máximo es el del formato.

    `nombre` es la propiedad o el parámetro en que está el schema: decide entre int32 e int64.
    """
    if isinstance(nodo, list):
        for item in nodo:
            completar_formatos(item, nombre)
    elif isinstance(nodo, dict):
        completar_nodo(nodo, nombre)
        completar_hijos(nodo, nombre)


def completar_nodo(nodo: dict[str, Any], nombre: str | None) -> None:
    """Lo que se completa en el propio nodo, sin bajar a sus hijos."""
    if nodo.get("type") == "integer":
        nodo.setdefault("format", "int64" if nombre in ENTEROS_64 else "int32")
        nodo.setdefault("minimum", 0)
        nodo.setdefault("maximum", MAXIMO_ENTERO[nodo["format"]])
    if nodo.get("format") in MAX_LENGTH_FECHAS:
        nodo.setdefault("maxLength", MAX_LENGTH_FECHAS[nodo["format"]])
    if nodo.get("title") == "Links":
        completar_links(nodo)


def completar_links(nodo: dict[str, Any]) -> None:
    """Cada link del schema `Links` (texto o null) con el largo máximo `MAX_LENGTH_LINKS`."""
    for schema in nodo["properties"].values():
        for variante in schema.get("anyOf", [schema]):
            if variante.get("type") == "string":
                variante.setdefault("maxLength", MAX_LENGTH_LINKS)


def completar_hijos(nodo: dict[str, Any], nombre: str | None) -> None:
    """Baja a los hijos: cada propiedad con su nombre; lo demás con el del parámetro, si el nodo es uno."""
    if "in" in nodo and "name" in nodo:  # un parámetro
        nombre = nodo["name"]
    for clave, valor in nodo.items():
        if clave == "properties":
            for propiedad, schema in valor.items():
                completar_formatos(schema, propiedad)
        else:
            completar_formatos(valor, nombre)
