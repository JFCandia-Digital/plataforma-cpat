"""
Registro de las tareas programadas en cpat.tareas_programadas (backend/shared/tareas_programadas.py).
"""

import unittest
from datetime import datetime
from unittest import mock

import pytz

from backend.shared import tareas_programadas as tp

MOD = "backend.shared.tareas_programadas"


@tp.registrar_ejecucion("tarea_prueba")
def tarea_de_prueba(valor):
    if valor == "falla":
        raise RuntimeError("boom")
    return valor * 2


NOMBRE_TAREA_DE_PRUEBA = f"{__name__}.tarea_de_prueba"


def consultas(db):
    """(sql, params) de cada execute hecho con el DbConnector mockeado"""
    cursor = db.return_value.__enter__.return_value
    return [llamada.args for llamada in cursor.execute.call_args_list]


@mock.patch(f"{MOD}.DbConnector")
class ProgramarTest(unittest.TestCase):
    def test_registra_pendiente_antes_de_encolar_con_el_mismo_job_id(self, db):
        orden = mock.Mock()
        db.return_value.__enter__.return_value.execute.side_effect = lambda *a: orden.insert()
        cola = mock.Mock()

        def encolar(*_args, **kwargs):
            orden.enqueue_at()
            return mock.Mock(id=kwargs["job_id"])

        cola.enqueue_at.side_effect = encolar
        fecha = pytz.timezone("Chile/Continental").localize(datetime(2026, 12, 8, 5, 0))

        job_id = tp.programar(
            cola, fecha, tarea_de_prueba, 3, nombre_tarea="tarea_prueba", descripcion="desc", job_timeout=60
        )

        self.assertEqual([c[0] for c in orden.mock_calls], ["insert", "enqueue_at"])
        sql, params = consultas(db)[0]
        self.assertIn("INSERT INTO cpat.tareas_programadas", sql)
        nombre, descripcion, _, fecha_limite, _, estado, job_id_fila = params
        self.assertEqual((nombre, descripcion, estado), ("tarea_prueba", "desc", tp.PENDIENTE))
        self.assertEqual(fecha_limite, "2026-12-08T05:00:00-03:00")
        args, kwargs = cola.enqueue_at.call_args
        self.assertEqual(args, (fecha, tarea_de_prueba, 3))
        self.assertEqual(kwargs, {"job_id": job_id_fila, "job_timeout": 60})
        self.assertEqual(job_id, job_id_fila)

    def test_sin_fecha_encola_de_inmediato(self, db):
        cola = mock.Mock()
        cola.enqueue.side_effect = lambda *a, **kw: mock.Mock(id=kw["job_id"])

        job_id = tp.programar(cola, None, tarea_de_prueba, nombre_tarea="tarea_prueba")

        cola.enqueue_at.assert_not_called()
        self.assertEqual(cola.enqueue.call_args.kwargs["job_id"], job_id)

    def test_si_falla_el_enqueue_marca_error_y_relanza(self, db):
        cola = mock.Mock()
        cola.enqueue_at.side_effect = ConnectionError("redis caído")

        with self.assertRaises(ConnectionError):
            tp.programar(cola, datetime(2026, 12, 8, 5), tarea_de_prueba, nombre_tarea="tarea_prueba")

        sql, params = consultas(db)[1]
        self.assertIn("UPDATE cpat.tareas_programadas", sql)
        self.assertEqual(params[0], tp.ERROR)
        self.assertEqual(params[1], "No se pudo programar: ConnectionError: redis caído")
        self.assertEqual(params[-2:], (tp.PENDIENTE, tp.EN_EJECUCION))

    def test_si_falla_la_bd_igual_encola(self, db):
        db.side_effect = RuntimeError("bd caída")
        cola = mock.Mock()
        cola.enqueue_at.return_value.id = "job-1"

        with self.assertLogs(MOD, level="ERROR"):
            job_id = tp.programar(cola, datetime(2026, 12, 8, 5), tarea_de_prueba, nombre_tarea="tarea_prueba")

        self.assertEqual(job_id, "job-1")


@mock.patch(f"{MOD}.DbConnector")
@mock.patch(f"{MOD}.get_current_job")
class RegistrarEjecucionTest(unittest.TestCase):
    def test_mantiene_el_nombre_con_que_rq_busca_la_funcion(self, _job, _db):
        self.assertEqual(f"{tarea_de_prueba.__module__}.{tarea_de_prueba.__qualname__}", NOMBRE_TAREA_DE_PRUEBA)

    def test_ok_marca_en_ejecucion_y_completada(self, job, db):
        job.return_value = mock.Mock(id="job-1", func_name=NOMBRE_TAREA_DE_PRUEBA)

        self.assertEqual(tarea_de_prueba(4), 8)

        (sql_inicio, params_inicio), (sql_fin, params_fin) = consultas(db)
        self.assertIn("ON CONFLICT (job_id) DO UPDATE", sql_inicio)
        self.assertEqual(params_inicio[0], "tarea_prueba")
        self.assertEqual(params_inicio[5:7], (tp.EN_EJECUCION, "job-1"))
        self.assertIn("UPDATE cpat.tareas_programadas", sql_fin)
        self.assertEqual(params_fin[:2], (tp.COMPLETADA, None))
        self.assertEqual(params_fin[-1], "job-1")

    def test_error_marca_error_con_detalle_y_relanza(self, job, db):
        job.return_value = mock.Mock(id="job-1", func_name=NOMBRE_TAREA_DE_PRUEBA)

        with self.assertRaises(RuntimeError):
            tarea_de_prueba("falla")

        _, params_fin = consultas(db)[1]
        self.assertEqual(params_fin[:2], (tp.ERROR, "RuntimeError: boom"))
        self.assertEqual(params_fin[-1], "job-1")

    def test_fuera_de_rq_no_registra(self, job, db):
        job.return_value = None

        self.assertEqual(tarea_de_prueba(1), 2)
        self.assertEqual(consultas(db), [])

    def test_llamada_desde_otro_job_no_registra_con_el_id_ajeno(self, job, db):
        job.return_value = mock.Mock(id="job-otro", func_name="backend.otro.modulo.funcion")

        tarea_de_prueba(1)

        self.assertEqual(consultas(db), [])

    def test_si_falla_la_bd_la_tarea_igual_corre(self, job, db):
        job.return_value = mock.Mock(id="job-1", func_name=NOMBRE_TAREA_DE_PRUEBA)
        db.side_effect = RuntimeError("bd caída")

        with self.assertLogs(MOD, level="ERROR"):
            self.assertEqual(tarea_de_prueba(5), 10)

    def test_detalle_recortado(self, job, db):
        texto = tp.describir_error(ValueError("x" * 5000))

        self.assertEqual(len(texto), tp.LARGO_MAXIMO_DETALLE)
        self.assertTrue(texto.startswith("ValueError: x"))


@mock.patch(f"{MOD}.DbConnector")
class MarcasTest(unittest.TestCase):
    def test_cancelada_solo_si_sigue_pendiente(self, db):
        tp.marcar_cancelada("job-1")

        sql, params = consultas(db)[0]
        self.assertIn("AND estado = %s", sql)
        self.assertEqual((params[0], params[2], params[3]), (tp.CANCELADA, "job-1", tp.PENDIENTE))

    def test_proceso_terminado_cierra_la_fila_abierta_con_error(self, db):
        tp.registrar_proceso_terminado(mock.Mock(id="job-1"), 123, 9, None)

        sql, params = consultas(db)[0]
        self.assertIn("estado IN (%s, %s)", sql)
        self.assertEqual(params[0], tp.ERROR)
        self.assertIn("timeout u OOM", params[1])
        self.assertEqual(params[4:], ("job-1", tp.PENDIENTE, tp.EN_EJECUCION))


class TextoFechaTest(unittest.TestCase):
    def test_sin_zona_se_toma_como_hora_de_chile(self):
        self.assertEqual(tp._texto_fecha(datetime(2026, 7, 1, 5, 0)), "2026-07-01T05:00:00-04:00")

    def test_con_zona_se_pasa_a_hora_de_chile(self):
        utc = pytz.utc.localize(datetime(2026, 12, 8, 8, 0))
        self.assertEqual(tp._texto_fecha(utc), "2026-12-08T05:00:00-03:00")


if __name__ == "__main__":
    unittest.main()
