"""Middlewares ASGI "puros" (sin BaseHTTPMiddleware): envuelven toda la app, también el manejo de errores.

Un middleware ASGI recibe `(scope, receive, send)`: `scope` describe la petición y `send` es cómo se
manda la respuesta. Para cambiar los headers de la respuesta se envuelve `send`.
"""

import asyncio
import json
import logging
import re
import time
from typing import Any

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from public_api.core.config import Settings
from public_api.core.context import request_id_desde_header, request_id_var
from public_api.core.errors import PROBLEM_MEDIA_TYPE, RETRY_AFTER_S, ErrorCode, problem_body
from public_api.core.rate_limit import STATE_KEY as RATE_LIMIT_STATE_KEY

access_logger = logging.getLogger("public_api.access")
logger = logging.getLogger("public_api")

CLIENT_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{3,64}$")
RUTAS_SIN_HTTPS = {"/health", "/ready"}  # los probes del kubelet llegan por HTTP
RUTAS_DOCS = {"/docs", "/docs/oauth2-redirect", "/redoc"}
STATUS_WARNING = {400, 405, 422, 429}
# El mensaje ASGI que inicia la respuesta (status y headers); después vienen los `http.response.body`.
HTTP_RESPONSE_START = "http.response.start"

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
}
CSP_DATOS = "default-src 'none'; frame-ancestors 'none'"
# Swagger UI y ReDoc cargan JS y CSS desde cdn.jsdelivr.net y usan scripts inline.
CSP_DOCS = (
    "default-src 'none'; "
    "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
    "font-src https://fonts.gstatic.com; "
    "img-src 'self' data: https://fastapi.tiangolo.com https://cdn.redoc.ly; "
    "connect-src 'self'; worker-src blob:; frame-ancestors 'none'"
)


async def send_problem(
    send: Send, scope: Scope, error_code: ErrorCode, detail: str, headers: dict[str, str] | None = None
) -> None:
    """Manda una respuesta `application/problem+json` directo por ASGI (para los errores de los middlewares)."""
    body = json.dumps(problem_body(error_code, detail, scope["path"]), ensure_ascii=False).encode()
    raw_headers = [(b"content-type", PROBLEM_MEDIA_TYPE.encode()), (b"content-length", str(len(body)).encode())]
    raw_headers += [(k.lower().encode(), v.encode()) for k, v in (headers or {}).items()]
    await send({"type": HTTP_RESPONSE_START, "status": error_code.status, "headers": raw_headers})
    await send({"type": "http.response.body", "body": body})


def client_id_desde_header(valor: str | None) -> str | None:
    """`X-Client-Id` solo identifica al consumidor en logs y métricas: no da acceso ni cambia el límite."""
    if valor is None:
        return None
    return valor if CLIENT_ID_PATTERN.fullmatch(valor) else "invalid"


def nivel_de_log(status: int) -> int:
    """El nivel del access log: ERROR en los 5xx, WARNING en los errores del cliente que vale mirar, INFO el resto."""
    if status >= 500:
        return logging.ERROR
    return logging.WARNING if status in STATUS_WARNING else logging.INFO


class RequestContextMiddleware:
    """El más externo: request id, headers de seguridad, HTTPS, access log y el 500 de último recurso."""

    def __init__(self, app: ASGIApp, settings: Settings) -> None:
        self.app = app
        self.force_https = settings.force_https
        self.docs_enabled = settings.docs_enabled

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)
        request_id = request_id_desde_header(headers.get("x-request-id"))
        token = request_id_var.set(request_id)
        inicio = time.perf_counter()
        estado = {"status": 500, "started": False}

        async def send_with_headers(message: Message) -> None:
            if message["type"] == HTTP_RESPONSE_START:
                estado["status"], estado["started"] = message["status"], True
                response_headers = MutableHeaders(scope=message)
                self.add_headers(response_headers, scope["path"], request_id, message["status"])
                # La dependencia de rate limit deja sus headers en `scope["state"]`; aquí salen en toda respuesta.
                response_headers.update(scope.get("state", {}).get(RATE_LIMIT_STATE_KEY, {}))
            await send(message)

        try:
            if self.force_https and scope["scheme"] != "https" and scope["path"] not in RUTAS_SIN_HTTPS:
                await send_problem(send_with_headers, scope, ErrorCode.BAD_REQUEST, "La API solo responde por HTTPS")
            else:
                await self.app(scope, receive, send_with_headers)
        except Exception:
            logger.exception("Error no controlado en %s", scope["path"])
            if not estado["started"]:
                await send_problem(send_with_headers, scope, ErrorCode.INTERNAL_ERROR, "Ocurrió un error inesperado")
        finally:
            self.access_log(scope, headers, int(estado["status"]), inicio)
            request_id_var.reset(token)

    def add_headers(self, headers: MutableHeaders, path: str, request_id: str, status: int) -> None:
        headers["X-Request-ID"] = request_id
        for nombre, valor in SECURITY_HEADERS.items():
            headers[nombre] = valor
        es_docs = self.docs_enabled and path in RUTAS_DOCS
        headers["Content-Security-Policy"] = CSP_DOCS if es_docs else CSP_DATOS
        if status >= 400:
            headers["Cache-Control"] = "no-store"

    def access_log(self, scope: Scope, headers: Headers, status: int, inicio: float) -> None:
        nivel = nivel_de_log(status)
        cliente = scope.get("client")
        datos: dict[str, Any] = {
            "method": scope["method"],
            "path": scope["path"],
            "query": scope["query_string"].decode("latin-1")[:512],
            "status": status,
            "duration_ms": round((time.perf_counter() - inicio) * 1000, 1),
            "client_ip": cliente[0] if cliente else None,
            "client_id": client_id_desde_header(headers.get("x-client-id")),
        }
        access_logger.log(nivel, "%s %s %s", datos["method"], datos["path"], status, extra=datos)


class RequestTimeoutMiddleware:
    """Tope de tiempo por petición. Cancelar la tarea cancela también la consulta en curso."""

    def __init__(self, app: ASGIApp, timeout_s: float) -> None:
        self.app = app
        self.timeout_s = timeout_s

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        started = False

        async def send_tracking(message: Message) -> None:
            nonlocal started
            started = started or message["type"] == HTTP_RESPONSE_START
            await send(message)

        inicio = time.perf_counter()
        try:
            async with asyncio.timeout(self.timeout_s):
                await self.app(scope, receive, send_tracking)
        except TimeoutError:
            duracion_ms = round((time.perf_counter() - inicio) * 1000)
            logger.error("Tope por petición superado en %s (%s ms)", scope["path"], duracion_ms)
            if started:
                raise  # la respuesta ya empezó: solo queda cortar la conexión
            await send_problem(
                send,
                scope,
                ErrorCode.REQUEST_TIMEOUT,
                f"La solicitud superó el tope de {self.timeout_s:g} s; intenta de nuevo o acota la consulta",
                headers={"Retry-After": RETRY_AFTER_S},
            )
