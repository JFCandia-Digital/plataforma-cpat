"""Trace ID en cada línea de log.

Grafana enlaza una traza con sus logs buscando el trace ID en el texto de la
línea. Con OTEL_PYTHON_LOG_CORRELATION=true la instrumentación de logging
agrega otelTraceID y otelSpanID a cada registro, pero solo si está activa: en
desarrollo local o en los tests no lo está, y un formato con %(otelTraceID)s
fallaría con KeyError. Este filtro pone "0" cuando faltan, como la
instrumentación cuando no hay span.
"""

from __future__ import annotations

import logging

CAMPOS = ("otelTraceID", "otelSpanID")


class OtelContextFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        for campo in CAMPOS:
            if not hasattr(record, campo):
                setattr(record, campo, "0")
        return True
