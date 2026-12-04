"""Punto de entrada: `uvicorn public_api.main:create_app --factory`."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.errors import ServerErrorMiddleware
from starlette.types import ASGIApp

from public_api.api import health
from public_api.api.v1.router import router as v1_router
from public_api.core.config import API_VERSION, Settings
from public_api.core.errors import EXCEPTION_HANDLERS
from public_api.core.logging import configure_logging
from public_api.core.middleware import RequestContextMiddleware, RequestTimeoutMiddleware
from public_api.core.rate_limit import RateLimiter
from public_api.core.telemetry import setup_telemetry
from public_api.db.session import build_engine
from public_api.openapi import configurar_openapi

# Headers que el navegador puede leer en una respuesta CORS.
# Cache-Control y Last-Modified el navegador ya los deja leer; ETag no.
CORS_EXPOSE_HEADERS = [
    "X-Request-ID",
    "ETag",
    "RateLimit-Limit",
    "RateLimit-Remaining",
    "RateLimit-Reset",
    "Retry-After",
]


class PublicApi(FastAPI):
    """FastAPI con nuestros dos middlewares justo por dentro del ServerErrorMiddleware de Starlette.

    `add_middleware` los dejaría por dentro de CORS y del manejo de errores; aquí quedan envolviendo todo lo
    demás, así el 500 y el 503 del tope también salen con request id y headers de seguridad. El
    ServerErrorMiddleware sigue siendo la capa más externa porque OpenTelemetry espera esa forma para
    instrumentar la app.
    """

    def build_middleware_stack(self) -> ASGIApp:
        settings: Settings = self.state.settings
        stack = super().build_middleware_stack()
        if not isinstance(stack, ServerErrorMiddleware):
            raise TypeError(f"Starlette cambió su pila de middlewares: {type(stack).__name__}")
        stack.app = RequestContextMiddleware(RequestTimeoutMiddleware(stack.app, settings.request_timeout_s), settings)
        return stack


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    configure_logging(settings)
    engine = build_engine(settings)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            await engine.dispose()

    docs_on = settings.docs_enabled
    app = PublicApi(
        title="CPAT API pública",
        version=API_VERSION,
        lifespan=lifespan,
        exception_handlers=EXCEPTION_HANDLERS,
        docs_url="/docs" if docs_on else None,
        redoc_url="/redoc" if docs_on else None,
        openapi_url="/openapi.json" if docs_on else None,
    )
    app.state.settings = settings
    app.state.engine = engine
    app.state.rate_limiter = RateLimiter(settings)
    if settings.cors_allowed_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_allowed_origins,
            allow_methods=["GET"],
            allow_headers=settings.cors_allowed_headers,
            allow_credentials=False,
            expose_headers=CORS_EXPOSE_HEADERS,
        )
    app.include_router(health.router)
    app.include_router(v1_router)
    configurar_openapi(app)
    setup_telemetry(app, settings)
    return app
