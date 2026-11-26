import unittest
from types import SimpleNamespace
from unittest import mock

from flask import Flask

from backend.modules.reporte.service import report_api
from backend.modules.reporte.service.report_api import ReportList


def make_app():
    app = Flask(__name__)
    # check_permission se prueba aparte: aquí siempre deja pasar.
    app.check_permission = mock.MagicMock()
    app.add_url_rule("/reports", view_func=ReportList.as_view("reports"))
    return app


class SetDocumentFiltersTest(unittest.TestCase):
    def test_error_en_opciones_sube_con_su_causa(self):
        documento = SimpleNamespace(name="Estado de avance", filters={"Año": {"options": [], "required": True}})
        with mock.patch.object(report_api, "get_available_years", side_effect=RuntimeError("falla consulta")):
            with self.assertRaisesRegex(RuntimeError, "falla consulta"):
                ReportList()._set_document_filters([documento])

    def test_agrega_opciones_y_requeridos(self):
        documento = SimpleNamespace(name="Estado de avance", filters={"Año": {"options": [], "required": True}})
        with mock.patch.object(report_api, "get_available_years", return_value=[2025, 2026]):
            result = ReportList()._set_document_filters([documento])
        self.assertEqual(result[0].filters["Año"]["options"], [2025, 2026])
        self.assertEqual(result[0].required, ["Año"])


class ReportListGetTest(unittest.TestCase):
    def setUp(self):
        self.db = mock.MagicMock()
        self.is_dti = mock.MagicMock(return_value=False)
        connector = mock.MagicMock()
        cursor = connector.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
        cursor.fetchone.return_value = {"id": 243, "tipo": "MUN"}
        patches = [
            mock.patch.object(report_api, "db", self.db),
            mock.patch.object(report_api, "is_dti_institution", self.is_dti),
            mock.patch.object(report_api, "_handle_cache", return_value=None),
            mock.patch.object(report_api, "period_transactions_enabled", return_value=True),
            mock.patch.object(report_api, "dump_reports", return_value=[]),
            mock.patch.object(report_api, "get_status_institution", return_value=False),
            mock.patch.object(report_api, "DbConnector", connector),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.client = make_app().test_client()

    def _get(self, perfil, query="document=true&cache=false"):
        headers = {"perfil": perfil, "oae": "243", "rut": "11111111", "current-path": "/reportes"}
        return self.client.get(f"/reports?{query}", headers=headers)

    def _oaes_consultadas(self):
        # is_dti_institution se llama dos veces (log e if): se revisa que todas usen la misma OAE.
        return {c.kwargs["oae"] for c in self.is_dti.call_args_list}

    def _oculta_reportes_cb(self):
        return any("acronimo" in str(arg) for c in self.db.mock_calls for arg in c.args)

    def test_admin_filtra_por_oae_id(self):
        r = self._get("1", "document=true&cache=false&oaeId=99")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self._oaes_consultadas(), {99})

    def test_admin_no_oculta_reportes_cb(self):
        self._get("1")
        self.assertFalse(self._oculta_reportes_cb())

    def test_otro_perfil_ignora_oae_id(self):
        r = self._get("8", "document=true&cache=false&oaeId=99")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self._oaes_consultadas(), {"243"})

    def test_otro_perfil_sin_dti_oculta_reportes_cb(self):
        self._get("8")
        self.assertTrue(self._oculta_reportes_cb())


if __name__ == "__main__":
    unittest.main()
