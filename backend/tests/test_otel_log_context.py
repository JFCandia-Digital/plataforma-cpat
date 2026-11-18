import io
import logging
import logging.config
import os
import sys
import unittest

import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from backend.shared.otel_log_context import OtelContextFilter  # noqa: E402

LOG_CONFIG = os.path.join(ROOT, "backend", "shared", "log_connector", "log_config.yaml")
TRACE_ID = "457b60b8d4786f2b703f7dc0979082ca"
SPAN_ID = "92bdd73c7b6823c2"


class OtelContextFilterTest(unittest.TestCase):
    def _record(self, **extra):
        record = logging.LogRecord("prueba", logging.INFO, __file__, 1, "mensaje", None, None)
        for clave, valor in extra.items():
            setattr(record, clave, valor)
        return record

    def test_sin_instrumentacion_pone_cero(self):
        record = self._record()
        self.assertTrue(OtelContextFilter().filter(record))
        self.assertEqual((record.otelTraceID, record.otelSpanID), ("0", "0"))

    def test_no_pisa_lo_que_puso_opentelemetry(self):
        record = self._record(otelTraceID=TRACE_ID, otelSpanID=SPAN_ID)
        OtelContextFilter().filter(record)
        self.assertEqual((record.otelTraceID, record.otelSpanID), (TRACE_ID, SPAN_ID))


class LogConfigTraceIdTest(unittest.TestCase):
    """El formato de log_config.yaml imprime el trace ID que busca Grafana."""

    def setUp(self):
        self.root = logging.getLogger()
        self.estado = (self.root.handlers[:], self.root.level)
        with open(LOG_CONFIG) as f:
            config = yaml.safe_load(f)
        config["disable_existing_loggers"] = False
        logging.config.dictConfig(config)
        self.salida = io.StringIO()
        for handler in self.root.handlers:
            handler.setStream(self.salida)

    def tearDown(self):
        self.root.handlers, nivel = self.estado
        self.root.setLevel(nivel)

    def test_linea_sin_traza(self):
        logging.getLogger("prueba").info("sin traza")
        self.assertIn("trace_id=0 span_id=0 | sin traza", self.salida.getvalue())

    def test_linea_con_traza(self):
        logging.getLogger("prueba").info("con traza", extra={"otelTraceID": TRACE_ID, "otelSpanID": SPAN_ID})
        self.assertIn(f"trace_id={TRACE_ID} span_id={SPAN_ID} | con traza", self.salida.getvalue())

    def test_excepcion_completa(self):
        try:
            1 / 0
        except ZeroDivisionError:
            logging.getLogger("prueba").exception("con traceback")
        salida = self.salida.getvalue()
        self.assertIn("ZeroDivisionError", salida)
        self.assertNotIn("--- Logging error ---", salida)


if __name__ == "__main__":
    unittest.main()
