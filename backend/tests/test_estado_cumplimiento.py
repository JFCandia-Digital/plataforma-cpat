"""GET /estado-cumplimiento: usa el oae_id de la URL. El Administrador consulta cualquier institución;
el resto, solo una donde tenga perfil."""

import os
import sys
import unittest
from unittest.mock import MagicMock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from backend.modules.administracion.models.db_manager_periods import ComplianceStatus  # noqa: E402
from backend.modules.administracion.utils.queries import Queries  # noqa: E402

RUT = "11111111"
OAE_URL = 30
CUMPLIMIENTO = {"oae_id": OAE_URL, "estado": 4, "fecha_cierre": "2026-10-01 00:00:00"}


def _cursor(*filas):
    cursor = MagicMock()
    cursor.fetchone.side_effect = list(filas)
    return cursor


class EstadoCumplimientoTest(unittest.TestCase):
    def setUp(self):
        self.queries = Queries()
        self.sql_perfil = self.queries.get_rut_profile(rut=RUT, oae=OAE_URL)
        self.sql_cumplimiento = self.queries.get_compliance_status(oae_id=OAE_URL)

    def _get(self, cursor, perfil):
        return ComplianceStatus().get(cursor, oae_id=OAE_URL, rut=RUT, perfil=perfil)

    def _sqls(self, cursor):
        return [c.args[0] for c in cursor.execute.call_args_list]

    def test_admin_consulta_cualquier_institucion_sin_validar_perfil(self):
        cursor = _cursor(CUMPLIMIENTO)
        self.assertEqual(self._get(cursor, perfil=1), (CUMPLIMIENTO, 200))
        self.assertEqual(self._sqls(cursor), [self.sql_cumplimiento])

    def test_con_perfil_en_la_oae_de_la_url(self):
        for perfil in (2, 3, 4, 5, 6, 7, 8):
            cursor = _cursor({"id": perfil, "descripcion": "x"}, CUMPLIMIENTO)
            self.assertEqual(self._get(cursor, perfil=perfil), (CUMPLIMIENTO, 200))
            self.assertEqual(self._sqls(cursor), [self.sql_perfil, self.sql_cumplimiento])

    def test_sin_perfil_en_la_oae_de_la_url(self):
        for perfil in (2, 6, 7):
            cursor = _cursor(None)
            respuesta, status = self._get(cursor, perfil=perfil)
            self.assertEqual(status, 403)
            self.assertIn("oae_id", respuesta)
            # No llega a consultar el cumplimiento
            self.assertEqual(self._sqls(cursor), [self.sql_perfil])

    def test_sin_periodo_aprobado(self):
        cursor = _cursor({"id": 2, "descripcion": "x"}, None)
        self.assertEqual(self._get(cursor, perfil=2), (None, 200))

    def test_sql_filtra_por_rut_y_oae_de_la_url(self):
        self.assertIn(f"\"rut\"='{RUT}'", self.sql_perfil)
        self.assertIn(f'"oae_id"={OAE_URL}', self.sql_perfil)
        self.assertIn(f'"oae_id"={OAE_URL}', self.sql_cumplimiento)


if __name__ == "__main__":
    unittest.main()
