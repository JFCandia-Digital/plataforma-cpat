import os
import sys
import unittest
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from backend.modules.caracterizacion.bussines import tarea_nocturna

MOD = 'backend.modules.caracterizacion.bussines.tarea_nocturna'


@mock.patch(f'{MOD}.programar_tarea_nocturna')
@mock.patch(f'{MOD}.actualiza_procedimientos_integraciones')
@mock.patch(f'{MOD}.carga_ctd_data', return_value='ok')
@mock.patch(f'{MOD}.get_current_job', return_value=mock.Mock(id='job-1'))
class EjecutarTareaNocturnaTest(unittest.TestCase):
    def test_ok_ejecuta_ambos_y_se_reprograma(self, _job, ctd, integ, programar):
        resultado = tarea_nocturna.ejecutar_tarea_nocturna()

        self.assertEqual(resultado, {'ctd': 'ok', 'integraciones': 'ok'})
        ctd.assert_called_once_with(rut=None)
        integ.assert_called_once_with()
        programar.assert_called_once_with(excluir_id='job-1')

    def test_error_en_ctd_no_detiene_integraciones(self, _job, ctd, integ, programar):
        ctd.side_effect = RuntimeError('ctd caído')

        resultado = tarea_nocturna.ejecutar_tarea_nocturna()

        self.assertEqual(resultado, {'ctd': 'error', 'integraciones': 'ok'})
        integ.assert_called_once_with()
        programar.assert_called_once_with(excluir_id='job-1')

    def test_error_en_integraciones_igual_se_reprograma(self, _job, ctd, integ, programar):
        integ.side_effect = RuntimeError('notificador caído')

        resultado = tarea_nocturna.ejecutar_tarea_nocturna()

        self.assertEqual(resultado, {'ctd': 'ok', 'integraciones': 'error'})
        programar.assert_called_once_with(excluir_id='job-1')

    def test_falla_al_reprogramar_no_rompe_la_tarea(self, _job, ctd, integ, programar):
        programar.side_effect = ConnectionError('redis caído')

        resultado = tarea_nocturna.ejecutar_tarea_nocturna()

        self.assertEqual(resultado, {'ctd': 'ok', 'integraciones': 'ok'})

    def test_sin_job_actual_reprograma_sin_excluir(self, job, ctd, integ, programar):
        job.return_value = None

        tarea_nocturna.ejecutar_tarea_nocturna()

        programar.assert_called_once_with(excluir_id=None)


if __name__ == '__main__':
    unittest.main()
