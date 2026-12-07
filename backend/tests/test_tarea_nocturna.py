import os
import sys
import unittest
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from backend.modules.caracterizacion.bussines import tarea_nocturna

MOD = "backend.modules.caracterizacion.bussines.tarea_nocturna"


@mock.patch(f"{MOD}.programar_tarea_nocturna")
@mock.patch(f"{MOD}.actualiza_procedimientos_integraciones")
@mock.patch(f"{MOD}.carga_ctd_data", return_value="ok")
@mock.patch(f"{MOD}.get_current_job", return_value=mock.Mock(id="job-1"))
class EjecutarTareaNocturnaTest(unittest.TestCase):
    def test_ok_ejecuta_ambos_y_se_reprograma(self, _job, ctd, integ, programar):
        resultado = tarea_nocturna.ejecutar_tarea_nocturna()

        self.assertEqual(resultado, {"ctd": "ok", "integraciones": "ok"})
        ctd.assert_called_once_with(rut=None)
        integ.assert_called_once_with()
        programar.assert_called_once_with(excluir_id="job-1")

    def test_error_en_ctd_no_detiene_integraciones_y_queda_como_error(self, _job, ctd, integ, programar):
        ctd.side_effect = RuntimeError("ctd caído")

        with self.assertRaises(tarea_nocturna.ErrorTareaNocturna) as error:
            tarea_nocturna.ejecutar_tarea_nocturna()

        self.assertIn("carga CTD: RuntimeError: ctd caído", str(error.exception))
        integ.assert_called_once_with()
        programar.assert_called_once_with(excluir_id="job-1")

    def test_error_en_integraciones_igual_se_reprograma(self, _job, ctd, integ, programar):
        integ.side_effect = RuntimeError("notificador caído")

        with self.assertRaises(tarea_nocturna.ErrorTareaNocturna) as error:
            tarea_nocturna.ejecutar_tarea_nocturna()

        self.assertEqual(str(error.exception), "integraciones: RuntimeError: notificador caído")
        programar.assert_called_once_with(excluir_id="job-1")

    def test_falla_al_reprogramar_corre_ambos_y_queda_como_error(self, _job, ctd, integ, programar):
        programar.side_effect = ConnectionError("redis caído")

        with self.assertRaises(tarea_nocturna.ErrorTareaNocturna) as error:
            tarea_nocturna.ejecutar_tarea_nocturna()

        self.assertIn("reprogramación: ConnectionError: redis caído", str(error.exception))
        ctd.assert_called_once_with(rut=None)
        integ.assert_called_once_with()

    def test_sin_job_actual_reprograma_sin_excluir(self, job, ctd, integ, programar):
        job.return_value = None

        tarea_nocturna.ejecutar_tarea_nocturna()

        programar.assert_called_once_with(excluir_id=None)


@mock.patch(f"{MOD}.existe_tarea_nocturna", return_value=None)
@mock.patch(f"{MOD}._obtener_cola")
@mock.patch(f"{MOD}.programar", return_value="job-nuevo")
class ProgramarTareaNocturnaTest(unittest.TestCase):
    def test_programa_con_registro_en_bd(self, programar, cola, _existe):
        job_id = tarea_nocturna.programar_tarea_nocturna()

        self.assertEqual(job_id, "job-nuevo")
        args, kwargs = programar.call_args
        self.assertEqual(args[0], cola.return_value)
        self.assertIs(args[2], tarea_nocturna.ejecutar_tarea_nocturna)
        self.assertEqual(kwargs["nombre_tarea"], "tarea_nocturna")
        self.assertEqual(kwargs["job_timeout"], tarea_nocturna.TAREA_NOCTURNA_TIMEOUT)

    def test_no_programa_si_ya_existe(self, programar, _cola, existe):
        existe.return_value = "job-existente"

        self.assertEqual(tarea_nocturna.programar_tarea_nocturna(), "job-existente")
        programar.assert_not_called()


if __name__ == "__main__":
    unittest.main()
