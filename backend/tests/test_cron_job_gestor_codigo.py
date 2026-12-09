"""
La clave del gestor de códigos no viaja como argumento del job RQ (hallazgos F6, F15 y F28).
"""

import logging
import os
import unittest
from datetime import datetime
from unittest.mock import MagicMock, patch

from rq import Queue

from backend.modules.administracion.scripts import code_generator
from backend.modules.administracion.utils import create_cron_job as cron

CLAVE = "ab" * 32
URL = "https://gestor.example"
ENTORNO = {"KEY_GESTOR_CODIGO": CLAVE, "URL_GESTOR_CODIGO": URL}


class CreateCronJobTest(unittest.TestCase):
    def crear(self):
        queue = MagicMock()
        queue.enqueue_at.return_value.id = "job-1"
        with (
            patch.dict(os.environ, ENTORNO),
            patch.object(cron, "get_redis"),
            patch.object(cron, "Queue", return_value=queue),
            # La fila Pendiente de cpat.tareas_programadas (programar)
            patch("backend.shared.tareas_programadas.DbConnector"),
            self.assertLogs(level=logging.DEBUG) as logs,
        ):
            job_id = cron.create_cron_job(datetime(2026, 12, 31, 23, 0), 7)
        return job_id, queue.enqueue_at.call_args, logs.output

    def test_clave_y_url_fuera_de_los_args(self):
        job_id, llamada, _ = self.crear()
        self.assertEqual(job_id, "job-1")
        _, funcion, *args = llamada.args
        self.assertIs(funcion, code_generator.iterate_insertion_codes)
        self.assertEqual(args, [7, "2026-12-31 23:00:00"])
        todo = repr(llamada)
        self.assertNotIn(CLAVE, todo)
        self.assertNotIn(URL, todo)

    def test_descripcion_explicita_sin_secretos(self):
        _, llamada, _ = self.crear()
        self.assertEqual(llamada.kwargs["description"], "iterate_insertion_codes(period_id=7)")

    def test_no_loguea_el_job(self):
        _, _, logs = self.crear()
        self.assertFalse(any(CLAVE in linea for linea in logs))

    def test_rq_toma_description_como_opcion_del_job(self):
        # rq.Queue.parse_args saca description de los kwargs: no llega a iterate_insertion_codes
        parsed = Queue.parse_args(
            code_generator.iterate_insertion_codes, 7, "2026-12-31 23:00:00", description="iterate_insertion_codes(7)"
        )
        self.assertIn("iterate_insertion_codes(7)", parsed)
        self.assertEqual(parsed[-2:], ((7, "2026-12-31 23:00:00"), {}))


class IterateInsertionCodesTest(unittest.TestCase):
    def ejecutar(self, *args):
        with (
            patch.dict(os.environ, ENTORNO),
            patch.object(code_generator, "integration_pa_with_decodificador") as integrar,
            patch.object(code_generator, "close_period") as cerrar,
        ):
            code_generator.iterate_insertion_codes(*args)
        cerrar.assert_called_once_with(7)
        return integrar.call_args.args

    def test_lee_url_y_clave_del_entorno_del_worker(self):
        self.assertEqual(
            self.ejecutar(7, "2026-12-31 23:00:00"),
            (7, "2026-12-31 23:00:00", URL + "/admin/codificacion/31/codigo", CLAVE),
        )

    def test_jobs_ya_programados_con_4_args_siguen_funcionando(self):
        # Los jobs encolados antes del cambio traen url y key posicionales
        self.assertEqual(
            self.ejecutar(7, "2026-12-31 23:00:00", "u", "k"),
            (7, "2026-12-31 23:00:00", "u", "k"),
        )


if __name__ == "__main__":
    unittest.main()
