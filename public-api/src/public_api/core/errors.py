"""Errores de la API con el formato Problem Details (RFC 9457).

RFC 9457 es el estándar para describir errores HTTP en JSON: `type`, `title`, `status`,
`detail` e `instance`, más extensiones propias (`code`, `request_id`, `errors`).
"""

from collections.abc import Callable, Coroutine, Mapping
from enum import Enum
from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from sqlalchemy.exc import OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeoutError
from starlette.exceptions import HTTPException as StarletteHTTPException

PROBLEM_MEDIA_TYPE = "application/problem+json"
RETRY_AFTER_S = "30"


class ErrorCode(Enum):
    """Cada código con su status y su título fijos; el `type` se deriva del código."""

    BAD_REQUEST = ("bad_request", 400, "Solicitud inválida")
    NOT_FOUND = ("not_found", 404, "Recurso no encontrado")
    METHOD_NOT_ALLOWED = ("method_not_allowed", 405, "Método no permitido")
    VALIDATION_ERROR = ("validation_error", 422, "Parámetros inválidos")
    SERVICE_UNAVAILABLE = ("service_unavailable", 503, "Servicio no disponible")

    def __init__(self, code: str, status: int, title: str) -> None:
        self.code = code
        self.status = status
        self.title = title

    @property
    def type_uri(self) -> str:
        return f"urn:cpat:public-api:problem:{self.code.replace('_', '-')}"


class ApiError(Exception):
    """Error que los services lanzan; un handler lo convierte en `application/problem+json`."""

    error_code: ErrorCode = ErrorCode.BAD_REQUEST

    def __init__(
        self,
        detail: str,
        errors: list[dict[str, str]] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(detail)
        self.detail = detail
        self.errors = errors
        self.headers = headers


class BadRequest(ApiError):  # noqa: N818 (nombre fijado por el plan)
    error_code = ErrorCode.BAD_REQUEST


class NotFound(ApiError):  # noqa: N818 (nombre fijado por el plan)
    error_code = ErrorCode.NOT_FOUND


class ServiceUnavailable(ApiError):  # noqa: N818 (nombre fijado por el plan)
    error_code = ErrorCode.SERVICE_UNAVAILABLE


def problem_response(
    request: Request,
    error_code: ErrorCode,
    detail: str,
    errors: list[dict[str, str]] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    body: dict[str, Any] = {
        "type": error_code.type_uri,
        "title": error_code.title,
        "status": error_code.status,
        "detail": detail,
        # Solo la ruta: la query string puede traer datos del cliente.
        "instance": request.url.path,
        "code": error_code.code,
        # El request id se asigna en la fase 3 (RequestContextMiddleware).
        "request_id": None,
        "errors": errors,
    }
    return JSONResponse(body, status_code=error_code.status, headers=headers, media_type=PROBLEM_MEDIA_TYPE)


async def handle_api_error(request: Request, exc: ApiError) -> JSONResponse:
    return problem_response(request, exc.error_code, exc.detail, exc.errors, exc.headers)


async def handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    # Starlette lanza estas excepciones para rutas inexistentes (404) y métodos no soportados (405, con `Allow`).
    if exc.status_code == 405:
        return problem_response(request, ErrorCode.METHOD_NOT_ALLOWED, "Método no permitido", headers=exc.headers)
    if exc.status_code == 404:
        return problem_response(request, ErrorCode.NOT_FOUND, "Recurso no encontrado")
    return problem_response(request, ErrorCode.BAD_REQUEST, "Solicitud inválida")


async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    # Nunca se devuelve el `input` del cliente: solo el parámetro y el mensaje.
    errors = [{"parameter": str(error["loc"][-1]), "message": error["msg"]} for error in exc.errors()]
    return problem_response(request, ErrorCode.VALIDATION_ERROR, "Uno o más parámetros no son válidos", errors)


async def handle_database_unavailable(request: Request, _exc: Exception) -> JSONResponse:
    # Base caída, pool sin conexiones libres o consulta cortada por statement_timeout.
    return problem_response(
        request,
        ErrorCode.SERVICE_UNAVAILABLE,
        "La base de datos no está disponible; intenta de nuevo más tarde",
        headers={"Retry-After": RETRY_AFTER_S},
    )


# Se pasan a `FastAPI(exception_handlers=...)`: cada excepción con el handler que la convierte en Problem.
EXCEPTION_HANDLERS: dict[int | type[Exception], Callable[[Request, Any], Coroutine[Any, Any, Response]]] = {
    ApiError: handle_api_error,
    StarletteHTTPException: handle_http_exception,
    RequestValidationError: handle_validation_error,
    OperationalError: handle_database_unavailable,
    PoolTimeoutError: handle_database_unavailable,
}
