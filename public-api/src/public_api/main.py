"""Punto de entrada: `uvicorn public_api.main:create_app --factory`."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from public_api.api import health
from public_api.api.v1.router import router as v1_router
from public_api.core.config import Settings
from public_api.core.errors import EXCEPTION_HANDLERS
from public_api.db.session import build_engine

# Versión del contrato (info.version de la spec). No es la versión del paquete.
API_VERSION = "1.0.0"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    engine = build_engine(settings)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        yield
        await engine.dispose()

    docs_on = settings.docs_enabled
    app = FastAPI(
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
    app.include_router(health.router)
    app.include_router(v1_router)
    return app
