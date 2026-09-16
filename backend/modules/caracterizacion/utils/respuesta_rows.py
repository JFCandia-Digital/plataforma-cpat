"""Mapeo de filas de cpat.respuestas.

execute_query usa RealDictCursor: zip(nombres_legacy, row) itera las claves
del dict y deja metadata = "metadata". json.loads revienta y el GET devolvía 404.
"""
from __future__ import annotations

import json
from datetime import date, datetime

COLS_SELECT_RESPUESTAS = [
    "id_procedimiento",
    "id_pregunta",
    "id_alternativa",
    "metadata",
    "rut_creador",
    "fecha_creacion",
    "fecha_actualizacion",
    "indice",
]


def row_get(row, key, index=None):
    if row is None:
        return None
    if isinstance(row, dict):
        if key in row:
            return row[key]
        if index is None:
            return None
        try:
            return row[index]
        except Exception:
            return None
    if index is None:
        return None
    try:
        return row[index]
    except Exception:
        return None


def pregunta_id_from_row(row):
    return row_get(row, "id_pregunta", 1)


def tipo_procedimiento_from_row(row):
    return row_get(row, "tipo_procedimiento", 0)


def _json_ready(value):
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return value


def map_respuesta_row(row) -> dict | None:
    if row is None:
        return None
    mapped = {
        col: _json_ready(row_get(row, col, i))
        for i, col in enumerate(COLS_SELECT_RESPUESTAS)
    }
    metadata = mapped.get("metadata")
    if isinstance(metadata, (bytes, bytearray)):
        metadata = metadata.decode("utf-8")
        mapped["metadata"] = metadata
    if isinstance(mapped.get("metadata"), str) and mapped["metadata"]:
        mapped["metadata"] = json.loads(mapped["metadata"])
    mapped["codigo_procedimiento"] = mapped.get("id_procedimiento")
    return mapped
