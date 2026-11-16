import os
import sys
import unittest
from unittest.mock import MagicMock, patch

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from opentelemetry import trace  # noqa: E402
from opentelemetry.sdk.trace import TracerProvider  # noqa: E402
from opentelemetry.sdk.trace.export import SimpleSpanProcessor  # noqa: E402
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter  # noqa: E402
from opentelemetry.trace import SpanKind, StatusCode  # noqa: E402
from rq import Worker  # noqa: E402

from backend.shared import rq_tracing  # noqa: E402

_EXPORTER = InMemorySpanExporter()
_PROVIDER = TracerProvider()
_PROVIDER.add_span_processor(SimpleSpanProcessor(_EXPORTER))


class TracedWorkerTest(unittest.TestCase):
    def setUp(self):
        _EXPORTER.clear()
        # El tracer del módulo es un proxy del global; acá se apunta a uno en memoria.
        patcher = patch.object(rq_tracing, "_tracer", _PROVIDER.get_tracer("test"))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.worker = object.__new__(rq_tracing.TracedWorker)
        self.job = MagicMock(id="job-1", func_name="backend.modules.x.tarea")
        self.queue = MagicMock()
        self.queue.name = "auditoria"

    def _run(self, result):
        with (
            patch.object(Worker, "perform_job", return_value=result) as perform,
            patch.object(rq_tracing, "_flush") as flush,
        ):
            ok = self.worker.perform_job(self.job, self.queue)
        perform.assert_called_once_with(self.job, self.queue)
        flush.assert_called_once()
        return ok, _EXPORTER.get_finished_spans()

    def test_job_ok_is_one_consumer_span(self):
        ok, spans = self._run(True)
        self.assertTrue(ok)
        self.assertEqual(len(spans), 1)
        span = spans[0]
        self.assertEqual(span.name, "process auditoria")
        self.assertEqual(span.kind, SpanKind.CONSUMER)
        self.assertEqual(span.attributes["messaging.destination.name"], "auditoria")
        self.assertEqual(span.attributes["messaging.message.id"], "job-1")
        self.assertEqual(span.attributes["code.function.name"], "backend.modules.x.tarea")
        self.assertNotEqual(span.status.status_code, StatusCode.ERROR)

    def test_failed_job_marks_the_span_as_error(self):
        ok, spans = self._run(False)
        self.assertFalse(ok)
        self.assertEqual(spans[0].status.status_code, StatusCode.ERROR)

    def test_flush_without_sdk_is_a_no_op(self):
        with patch.object(rq_tracing.trace, "get_tracer_provider", return_value=object()):
            rq_tracing._flush()


if __name__ == "__main__":
    unittest.main()
