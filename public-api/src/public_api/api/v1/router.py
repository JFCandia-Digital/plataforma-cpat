"""Versión 1 del contrato: todas las rutas de datos cuelgan de /cpat/v1."""

from fastapi import APIRouter

from public_api.api.v1 import preguntas_respuestas, registros, transacciones

router = APIRouter(prefix="/cpat/v1")
router.include_router(preguntas_respuestas.router)
router.include_router(registros.router)
router.include_router(transacciones.router)
