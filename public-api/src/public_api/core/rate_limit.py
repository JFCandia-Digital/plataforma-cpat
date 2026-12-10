"""Rate limit por IP con `limits` (ventana móvil). En Redis, el contador es compartido entre todos los pods.

Se usa como dependencia: el router `/api/v1` aplica el límite general y transacciones suma el suyo.
"""

import asyncio
import logging
import math
import time
from typing import Annotated

from fastapi import Depends, Request
from limits import RateLimitItem, parse
from limits.aio.storage import Storage
from limits.aio.strategies import MovingWindowRateLimiter
from limits.storage import storage_from_string

from public_api.core.config import Settings
from public_api.core.errors import RateLimited

logger = logging.getLogger("public_api")

NAMESPACE = "cpat-public-api"
UNIDADES = {"second": "segundo", "minute": "minuto", "hour": "hora", "day": "día", "month": "mes", "year": "año"}
# Clave en `request.state` (o sea, en `scope["state"]`): RequestContextMiddleware copia estos headers a la respuesta.
STATE_KEY = "rate_limit_headers"
# Lo más que se espera al storage por solicitud (las dos llamadas juntas). Redis responde en milisegundos; si no
# contesta (red cortada, failover), la espera de la librería llega a ~25 s y el tope por petición (20 s) respondería
# 503: con este tope la solicitud pasa sin contar, igual que cuando Redis rechaza la conexión.
TIEMPO_MAX_STORAGE_S = 0.5


class RateLimiter:
    """Un limitador por app, creado al arrancar con el storage de `RATE_LIMIT_STORAGE_URI`."""

    def __init__(self, settings: Settings) -> None:
        self.enabled = settings.rate_limit_enabled
        storage = storage_from_string(settings.rate_limit_storage_uri.get_secret_value())
        if not isinstance(storage, Storage):
            raise TypeError("RATE_LIMIT_STORAGE_URI tiene que ser async (async+redis:// o async+memory://)")
        self.limiter = MovingWindowRateLimiter(storage)
        self.general = parse(settings.rate_limit_default)
        self.transacciones = parse(settings.rate_limit_transacciones)

    async def check(self, request: Request, limite: RateLimitItem, nombre: str) -> None:
        """Cuenta la solicitud; si se pasó del límite, lanza `RateLimited` (429)."""
        if not self.enabled:
            return
        # Con --proxy-headers, uvicorn ya puso aquí la IP real (solo si la conexión viene de un proxy de confianza).
        # X-Client-Id no entra en la clave: si entrara, cambiarlo reiniciaría el contador.
        ip = request.client.host if request.client else "desconocida"
        try:
            async with asyncio.timeout(TIEMPO_MAX_STORAGE_S):
                permitido = await self.limiter.hit(limite, NAMESPACE, nombre, ip)
                stats = await self.limiter.get_window_stats(limite, NAMESPACE, nombre, ip)
        except Exception:  # también TimeoutError: el storage no contestó a tiempo
            # Sin storage no hay cómo contar: es mejor responder que cortar la API completa.
            logger.warning("Rate limit sin storage disponible; la solicitud pasa sin contar", exc_info=True)
            return

        reset_s = max(0, math.ceil(stats.reset_time - time.time()))
        headers = {
            "RateLimit-Limit": str(limite.amount),
            "RateLimit-Remaining": str(stats.remaining),
            "RateLimit-Reset": str(reset_s),
        }
        guardar_headers(request, headers)
        if not permitido:
            raise RateLimited(
                f"Superaste el límite de {limite.amount} solicitudes por {UNIDADES[limite.GRANULARITY.name]}; "
                f"intenta de nuevo en {max(reset_s, 1)} s",
                headers={**headers, "Retry-After": str(max(reset_s, 1))},
            )


def guardar_headers(request: Request, headers: dict[str, str]) -> None:
    """Si aplican dos límites (transacciones), la respuesta muestra el que queda más cerca de agotarse."""
    previos: dict[str, str] | None = getattr(request.state, STATE_KEY, None)
    if previos is None or int(headers["RateLimit-Remaining"]) <= int(previos["RateLimit-Remaining"]):
        setattr(request.state, STATE_KEY, headers)


def get_rate_limiter(request: Request) -> RateLimiter:
    limiter: RateLimiter = request.app.state.rate_limiter
    return limiter


async def limite_general(request: Request, limiter: Annotated[RateLimiter, Depends(get_rate_limiter)]) -> None:
    """Dependencia del router `/api/v1`: `RATE_LIMIT_DEFAULT` por IP."""
    await limiter.check(request, limiter.general, "general")


async def limite_transacciones(request: Request, limiter: Annotated[RateLimiter, Depends(get_rate_limiter)]) -> None:
    """Dependencia extra de transacciones (la consulta más cara): `RATE_LIMIT_TRANSACCIONES` por IP."""
    await limiter.check(request, limiter.transacciones, "transacciones")
