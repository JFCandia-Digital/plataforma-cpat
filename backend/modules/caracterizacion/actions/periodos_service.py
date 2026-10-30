"""Antes era un GET loopback a /estado-periodo; ahora llama a la lib periodos."""

from backend.shared.periodos import preguntas_habilitadas_actuales


def fetch_preguntas_habilitadas(oae_id) -> dict:
    return preguntas_habilitadas_actuales(oae_id, modulo="caracterizacion")
