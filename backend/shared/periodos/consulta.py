"""Reemplazo in-process del loopback HTTP a /estado-periodo que hacían
caracterizacion, contenido y transaccion (periodos_service.py)."""

import logging

from backend.shared.periodos.estado_periodo import obtener_estado_periodo

logger = logging.getLogger(__name__)

# Lo que devolvía el loopback cuando /estado-periodo fallaba o no traía preguntas.
SIN_PREGUNTAS = {"periodo_id": 0, "periodo_abierto": False, "preguntas_habilitadas": []}


def _identidad_request() -> dict:
    """rut + headers (oae, perfil) de la petición en curso, como los reenviaba el loopback."""
    try:
        from flask import has_request_context, request
    except ImportError:
        return {}
    if not has_request_context():
        return {}
    return {"rut": request.headers.get("rut"), "headers": request.headers}


def estado_periodo_actual(oae_id, modulo: str) -> tuple[dict, int]:
    """Igual que GET /estado-periodo?oae_id=&modulo= con los headers de la petición en curso."""
    try:
        oae_id = int(oae_id)
    except (TypeError, ValueError):
        return {"oae_id": ["Not a valid integer."]}, 400
    return obtener_estado_periodo(oae_id, modulo, **_identidad_request())


def preguntas_habilitadas_actuales(oae_id, modulo: str = "caracterizacion") -> dict:
    """Estado del periodo si trae preguntas_habilitadas; si no, SIN_PREGUNTAS."""
    try:
        data, status = estado_periodo_actual(oae_id, modulo)
    except Exception:
        logger.exception("Error al consultar el estado del periodo")
        return dict(SIN_PREGUNTAS)
    if status != 200 or "preguntas_habilitadas" not in data:
        logger.warning(f"Sin preguntas habilitadas (status {status}). Retornando default")
        return dict(SIN_PREGUNTAS)
    return data
