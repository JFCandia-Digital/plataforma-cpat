"""Un span de OpenTelemetry por job de RQ.

RQ no tiene instrumentación de OpenTelemetry: sin esto un job no aparece como
traza, solo sus consultas sueltas. Cada job corre en un proceso hijo (work
horse) que termina con os._exit(), sin pasar por el cierre normal del SDK, así
que los spans se envían antes de salir.
"""

from __future__ import annotations

from opentelemetry import trace
from opentelemetry.trace import SpanKind, Status, StatusCode
from rq import Worker

_tracer = trace.get_tracer(__name__)

# Tope para enviar los spans del job antes de que el work horse termine.
_FLUSH_TIMEOUT_MS = 5000


def _flush() -> None:
    # Sin SDK (OTEL_SDK_DISABLED=true) el proveedor es el no-op y no tiene
    # force_flush.
    flush = getattr(trace.get_tracer_provider(), "force_flush", None)
    if flush is not None:
        flush(_FLUSH_TIMEOUT_MS)


class TracedWorker(Worker):
    """Worker de RQ que envuelve cada job en un span CONSUMER."""

    def perform_job(self, job, queue) -> bool:
        attributes = {
            "messaging.system": "rq",
            "messaging.operation.type": "process",
            "messaging.destination.name": queue.name,
            "messaging.message.id": job.id,
            "code.function.name": job.func_name or "",
        }
        try:
            with _tracer.start_as_current_span(
                f"process {queue.name}", kind=SpanKind.CONSUMER, attributes=attributes
            ) as span:
                ok = super().perform_job(job, queue)
                if not ok:
                    # RQ ya registró la excepción y marcó el job como fallido.
                    span.set_status(Status(StatusCode.ERROR, "job failed"))
                return ok
        finally:
            _flush()
