import os
import sys
import tempfile
import unittest
from unittest.mock import MagicMock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
LIB = os.path.join(ROOT, 'libs', 'db-connector')
if LIB not in sys.path:
    sys.path.insert(0, LIB)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from cpat_api.modules.reporte.service.ct_export import (
    ct_sql_params,
    headers_and_keys,
    is_central_filter,
    is_municipality_filter,
    report_job_timeout,
    safe_job_error,
    write_ct_report,
)


ORDEN = {
    "codigo_institucion": "Código de la institución",
    "nombre_institucion": "Nombre de la institución",
    "codigo_registro": "Código del registro",
    "enero": "Enero",
    "id_registro": "id_registro",
}


class CtExportHelpersTest(unittest.TestCase):
    def test_municipality_aliases(self):
        self.assertTrue(is_municipality_filter("Municipios"))
        self.assertTrue(is_municipality_filter("Municipalidad"))
        self.assertTrue(is_municipality_filter(" municipio "))
        self.assertFalse(is_municipality_filter("Nivel central"))
        self.assertFalse(is_municipality_filter(None))
        self.assertFalse(is_municipality_filter(""))

    def test_central_filter(self):
        self.assertTrue(is_central_filter("Nivel central"))
        self.assertFalse(is_central_filter("Municipios"))

    def test_sql_params_admin_municipios(self):
        self.assertEqual(ct_sql_params(2024, True, 99, True), (1, 0, 2024))
        self.assertEqual(ct_sql_params(2024, False, 99, True), (0, 0, 2024))
        self.assertEqual(ct_sql_params(2024, False, 15, False), (0, 15, 2024))

    def test_timeout_heavy_ct(self):
        old = os.environ.pop("REPORT_JOB_TIMEOUT_HEAVY", None)
        old2 = os.environ.pop("REPORT_JOB_TIMEOUT", None)
        try:
            self.assertEqual(report_job_timeout("CT", 3), 3600)
            self.assertEqual(report_job_timeout("PS", 2), 1800)
            self.assertEqual(report_job_timeout("xx", 7), 3600)
        finally:
            if old is not None:
                os.environ["REPORT_JOB_TIMEOUT_HEAVY"] = old
            if old2 is not None:
                os.environ["REPORT_JOB_TIMEOUT"] = old2

    def test_safe_job_error(self):
        missing = MagicMock()
        missing.exc_info = None
        self.assertIn("memoria", safe_job_error(missing))
        oom = MagicMock()
        oom.exc_info = "Traceback\nMemoryError"
        self.assertIn("memoria", safe_job_error(oom).lower())
        timeout = MagicMock()
        timeout.exc_info = "rq.timeouts.JobTimeoutException: Job exceeded"
        self.assertIn("tiempo", safe_job_error(timeout).lower())
        self.assertEqual(safe_job_error(None), "No se encontró el trabajo.")

    def test_headers_admin_drops_id(self):
        headers, keys = headers_and_keys(
            ORDEN,
            administrador=True,
            drop_admin=["id_registro"],
            drop_general=["Código de la institución", "Nombre de la institución"],
        )
        self.assertNotIn("id_registro", keys)
        self.assertIn("codigo_institucion", keys)
        self.assertIn("Código de la institución", headers)

    def test_headers_editor_drops_institution_columns(self):
        headers, keys = headers_and_keys(
            ORDEN,
            administrador=False,
            drop_admin=["id_registro"],
            drop_general=["Código de la institución", "Nombre de la institución"],
        )
        self.assertEqual(keys, ["codigo_registro", "enero", "id_registro"])
        self.assertNotIn("Código de la institución", headers)

    def test_write_csv_from_rows(self):
        rows = [
            {
                "codigo_institucion": "A",
                "nombre_institucion": "Inst",
                "codigo_registro": "PA-1",
                "enero": 3,
                "id_registro": 9,
            }
        ]
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = os.path.join(tmp, "ct.csv")
            n = write_ct_report(
                csv_path,
                "csv",
                year=2024,
                municipal=True,
                oae_id=1,
                administrador=True,
                column_order=ORDEN,
                drop_admin=["id_registro"],
                drop_general=[],
                rows=rows,
            )
            self.assertEqual(n, 1)
            with open(csv_path, encoding="utf-8") as handle:
                body = handle.read()
            self.assertIn("Código de la institución", body)
            self.assertIn("PA-1", body)
            self.assertNotIn("id_registro", body.splitlines()[0])

    def test_write_xlsx_from_rows(self):
        try:
            import xlsxwriter  # noqa: F401
        except ImportError:
            self.skipTest("xlsxwriter")
        rows = [
            {
                "codigo_institucion": "A",
                "nombre_institucion": "Inst",
                "codigo_registro": "PA-1",
                "enero": 3,
                "id_registro": 9,
            }
        ]
        with tempfile.TemporaryDirectory() as tmp:
            xlsx = os.path.join(tmp, "ct.xlsx")
            n = write_ct_report(
                xlsx,
                "xlsx",
                year=2024,
                municipal=True,
                oae_id=1,
                administrador=True,
                column_order=ORDEN,
                drop_admin=["id_registro"],
                drop_general=[],
                rows=rows,
            )
            self.assertEqual(n, 1)
            self.assertGreater(os.path.getsize(xlsx), 0)


if __name__ == "__main__":
    unittest.main()
