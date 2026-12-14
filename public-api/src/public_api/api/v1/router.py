"""Versión 1 del contrato: todas las rutas de datos cuelgan de /api/v1."""

from fastapi import APIRouter, Depends

from public_api.api.v1 import instituciones, preguntas_respuestas, registros, transacciones
from public_api.core.rate_limit import limite_general

# La dependencia del router corre antes que la de cada endpoint, y también cuando los parámetros son inválidos.
router = APIRouter(prefix="/api/v1", dependencies=[Depends(limite_general)])
router.include_router(instituciones.router)
router.include_router(preguntas_respuestas.router)
router.include_router(registros.router)
router.include_router(transacciones.router)
