import os
import sys
import unittest
from datetime import datetime

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from backend.modules.administracion.utils.period_overlap import (
    format_period_range,
    overlap_forbidden_message,
)


class PeriodOverlapMessageTest(unittest.TestCase):
    def test_names_the_overlapping_period(self):
        msg = overlap_forbidden_message(
            [
                {
                    "id": 12,
                    "nombre": "Prueba periodo actualización",
                    "fecha_inicio": datetime(2026, 9, 14, 11, 22),
                    "fecha_fin": datetime(2026, 9, 14, 23, 19),
                }
            ]
        )
        self.assertIn("Prueba periodo actualización", msg)
        self.assertIn("14/09/2026 11:22", msg)
        self.assertIn("14/09/2026 23:19", msg)
        self.assertIn("no coincida con un periodo existente", msg)

    def test_empty_keeps_fechas_key_contract(self):
        msg = overlap_forbidden_message([])
        self.assertTrue(msg.startswith("Las fechas se solapan con otros periodos."))

    def test_format_string_iso(self):
        self.assertEqual(format_period_range("2026-09-14T14:53"), "2026-09-14 14:53")


if __name__ == "__main__":
    unittest.main()
