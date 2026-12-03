"""
Acceso por perfil e institución en reportes y estadísticas (hallazgos F14, F20 y F32).
"""

import inspect
import sys
import types
import unittest
from types import SimpleNamespace
from unittest import mock

from flask import Flask

try:
    import weasyprint  # noqa: F401
except OSError:
    # macOS sin pango/gobject (brew install pango): estos tests no generan PDF
    _urls = types.ModuleType("weasyprint.urls")
    _urls.URLFetcher = type("URLFetcher", (), {})
    _weasy = types.ModuleType("weasyprint")
    _weasy.HTML, _weasy.urls = mock.MagicMock(), _urls
    sys.modules.update({"weasyprint": _weasy, "weasyprint.urls": _urls})

from backend.modules.reporte.service import report_file_api_custom, statistic  # noqa: E402
from backend.modules.reporte.service.report_file_api_custom import ReportFileContentCustom  # noqa: E402
from backend.modules.reporte.service.statistic import (  # noqa: E402
    StatisticDetail,
    StatisticGeneral,
    _is_oae_authorized,
)


def reporte(acronym="CAPF", only_admin=False, supported_formats=("xlsx",)):
    return SimpleNamespace(
        id=9, name="Reporte", acronym=acronym, only_admin=only_admin, supported_formats=list(supported_formats)
    )


class ReportFileContentTest(unittest.TestCase):
    """F14: generar un reporte exige ReportProfile activo; only_admin y los consolidados globales se restringen."""

    def setUp(self):
        self.db = mock.MagicMock()
        self.queue = mock.MagicMock()
        self.queue.enqueue.return_value.id = "job-1"
        for p in (
            mock.patch.object(report_file_api_custom, "db", self.db),
            mock.patch.object(report_file_api_custom, "queue", self.queue),
            mock.patch.object(report_file_api_custom, "report_job_timeout", return_value=60),
        ):
            p.start()
            self.addCleanup(p.stop)
        app = Flask(__name__)
        app.check_permission = mock.MagicMock()  # check_permission se prueba aparte
        app.add_url_rule("/reports/<int:report_id>/content", view_func=ReportFileContentCustom.as_view("content"))
        self.client = app.test_client()

    def get(self, perfil, report, con_acceso=True):
        self.db.get_or_404.return_value = report
        self.db.session.scalar.return_value = 1 if con_acceso else None
        headers = {"perfil": str(perfil), "oae": "30", "rut": "11111111", "current-path": "/reportes"}
        return self.client.get("/reports/9/content?format=xlsx", headers=headers)

    def test_sin_report_profile(self):
        response = self.get(8, reporte(), con_acceso=False)
        self.assertEqual(response.status_code, 403)
        self.queue.enqueue.assert_not_called()

    def test_con_report_profile(self):
        response = self.get(2, reporte())
        self.assertEqual(response.status_code, 202)
        self.queue.enqueue.assert_called_once()

    def test_only_admin(self):
        for perfil in (2, 3, 4, 5, 7, 8):
            self.assertEqual(self.get(perfil, reporte(only_admin=True)).status_code, 403, perfil)
        for perfil in (1, 6):
            self.assertEqual(self.get(perfil, reporte(only_admin=True)).status_code, 202, perfil)

    def test_invitado_general_genera_los_reportes_solo_admin_que_tiene_asignados(self):
        # Como en cpat.reportes: CT (id 7), CNAD, CMNA, CDRA y CPAD tienen solo_admin y reportes_perfiles 1 y 6
        for acronimo in ("CT", "CNAD", "CMNA", "CDRA", "CPAD"):
            self.assertEqual(self.get(6, reporte(acronimo, only_admin=True)).status_code, 202, acronimo)
        self.assertEqual(self.queue.enqueue.call_count, 5)

    def test_consolidados_globales_solo_admin_e_invitado_general(self):
        for acronimo in ("CNAD", "CMNA", "CDRA", "CPAD", "HAPF", "INST", "cnad"):
            for perfil in (2, 3, 4, 5, 7, 8):
                self.assertEqual(self.get(perfil, reporte(acronimo)).status_code, 403, (acronimo, perfil))
            for perfil in (1, 6):
                self.assertEqual(self.get(perfil, reporte(acronimo)).status_code, 202, (acronimo, perfil))
        self.assertEqual(self.queue.enqueue.call_count, 14)


class GenerateReportJobTest(unittest.TestCase):
    """El job repite el control de consolidados globales por si se encola desde otro lado."""

    def generar(self, perfil, acronimo="CNAD"):
        app = Flask(__name__)
        with (
            app.app_context(),
            mock.patch.object(report_file_api_custom, "db") as db,
            mock.patch.object(report_file_api_custom, "build_report_filepath", return_value="/tmp/x"),
        ):
            # sin formatos soportados: si pasa el control de perfil, falla después con "no soportado"
            db.get_or_404.return_value = reporte(acronimo, supported_formats=())
            with self.assertRaises(RuntimeError) as ctx:
                ReportFileContentCustom().generate_report_job(9, "XLSX", {"perfil": str(perfil)})
        return str(ctx.exception)

    def test_perfil_institucional_rechazado(self):
        for perfil in (0, 2, 7):
            self.assertIn("Filtro no valido", self.generar(perfil), perfil)

    def test_admin_e_invitado_general_pasan(self):
        for perfil in (1, 6):
            self.assertIn("no soportado", self.generar(perfil), perfil)


class IsOaeAuthorizedTest(unittest.TestCase):
    """F20/F32: alcance por institución de las estadísticas."""

    def autorizado(self, perfil, header, target, hija=False):
        cursor = mock.MagicMock()
        cursor.fetchone.return_value = (1,) if hija else None
        conector = mock.MagicMock()
        conector.return_value.__enter__.return_value = cursor
        with mock.patch("backend.shared.db_connector.connector.DbConnector", conector):
            resultado = _is_oae_authorized(perfil, header, target)
        return resultado, conector, cursor

    def test_admin_e_invitado_general(self):
        for perfil in (1, 6):
            self.assertTrue(self.autorizado(perfil, 10, 99)[0])

    def test_perfiles_institucionales_solo_su_oae(self):
        for perfil in (2, 3, 4, 5, 8):
            self.assertTrue(self.autorizado(perfil, 30, 30)[0])
            self.assertFalse(self.autorizado(perfil, 30, 31)[0])

    def test_ministerial_su_ministerio(self):
        resultado, conector, _ = self.autorizado(7, 100, 100)
        self.assertTrue(resultado)
        conector.assert_not_called()

    def test_ministerial_hija(self):
        resultado, conector, cursor = self.autorizado(7, 100, 30, hija=True)
        self.assertTrue(resultado)
        conector.assert_called_once_with(return_cursor=True)
        self.assertEqual(cursor.execute.call_args.args[1], (30, 100))

    def test_ministerial_hija_sin_filtro_de_vigencia(self):
        # Mismo alcance que caracterización, transacciones y eliminar.py: la relación padre, vigente o no
        _, _, cursor = self.autorizado(7, 100, 30, hija=True)
        sql = cursor.execute.call_args.args[0]
        self.assertIn("padre = %s", sql)
        self.assertNotIn("vigente", sql)

    def test_ministerial_ajena(self):
        self.assertFalse(self.autorizado(7, 100, 31, hija=False)[0])


class StatisticHandlersTest(unittest.TestCase):
    def llamar(self, clase, perfil, oae, target, funcion):
        handler = inspect.unwrap(clase.get)
        with mock.patch.object(statistic, funcion, return_value=({"ok": True}, 200)) as consulta:
            resultado = handler(clase(), {"perfil": perfil, "oae": oae}, target)
        return resultado, consulta

    def test_detalle_otra_institucion(self):
        resultado, consulta = self.llamar(StatisticDetail, 2, 30, 31, "get_estadisticas")
        self.assertEqual(resultado[1], 403)
        consulta.assert_not_called()

    def test_detalle_propia(self):
        _, consulta = self.llamar(StatisticDetail, 2, 30, 30, "get_estadisticas")
        consulta.assert_called_once_with(30)

    def test_detalle_sin_institucion_todas(self):
        # El inicio pide /reports/statistics sin id cuando el filtro de institución queda vacío
        for perfil in (1, 6):
            resultado, consulta = self.llamar(StatisticDetail, perfil, 30, None, "get_estadisticas")
            self.assertEqual(resultado, ({"ok": True}, 200), perfil)
            consulta.assert_called_once_with(None)

    def test_detalle_sin_institucion_otros_perfiles(self):
        for perfil in (2, 3, 4, 5, 7, 8):
            resultado, consulta = self.llamar(StatisticDetail, perfil, 30, None, "get_estadisticas")
            self.assertEqual(resultado[1], 403, perfil)
            consulta.assert_not_called()

    def test_detalle_id_invalido(self):
        resultado, consulta = self.llamar(StatisticDetail, 2, 30, "abc", "get_estadisticas")
        self.assertEqual(resultado[1], 400)
        consulta.assert_not_called()

    def test_general_otra_institucion(self):
        resultado, consulta = self.llamar(StatisticGeneral, 8, 30, 31, "get_statictis_general")
        self.assertEqual(resultado[1], 403)
        consulta.assert_not_called()

    def test_general_propia(self):
        resultado, consulta = self.llamar(StatisticGeneral, 7, 100, 100, "get_statictis_general")
        self.assertEqual(resultado, ({"ok": True}, 200))
        consulta.assert_called_once_with(100)


if __name__ == "__main__":
    unittest.main()
