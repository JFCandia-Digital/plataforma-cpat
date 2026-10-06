"""La lib periodos genera el mismo SQL que administracion para /estado-periodo."""
import os
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
for path in (ROOT, os.path.join(ROOT, 'backend', 'libs', 'periodos')):
    if path not in sys.path:
        sys.path.insert(0, path)

from backend.modules.administracion.utils.queries import Queries  # noqa: E402
from periodos import queries  # noqa: E402


class PeriodosLibParityTest(unittest.TestCase):
    def setUp(self):
        self.adm = Queries()

    def test_periodo_vigente(self):
        fecha = '2026-10-06 12:00:00'
        self.assertEqual(queries.periodo_vigente(fecha), self.adm.get_period(date=fecha))

    def test_estado_periodo_institucion(self):
        self.assertEqual(queries.estado_periodo_institucion(7, 5),
                         self.adm.get_period_oae_status(period_id=7, oae_id=5))

    def test_preguntas_habilitadas(self):
        self.assertEqual(queries.preguntas_habilitadas(7),
                         self.adm.available_questions_query(period_id=7))

    def test_cumplimiento(self):
        self.assertEqual(queries.cumplimiento(5), self.adm.get_compliance_status(oae_id=5))

    def test_primer_ingreso(self):
        t = self.adm.users_inst_prof
        esperado = self.adm.update_query(
            table=t, values=[(t.primer_ingreso, False)],
            where=[t.rut == 1, t.oae_id == '5', t.perfil_id == '2'])
        self.assertEqual(queries.marcar_primer_ingreso(1, '5', '2'), esperado)


if __name__ == '__main__':
    unittest.main()
