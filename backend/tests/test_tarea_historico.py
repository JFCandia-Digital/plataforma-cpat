"""
Tarea histórico diaria a las 05:00 de Chile, y registro en BD de las tareas programadas de administración.
"""

import unittest
from datetime import datetime, timedelta
from unittest import mock

import pytz

from backend.modules.administracion.scripts import code_generator
from backend.modules.administracion.utils import create_cron_job as cron

CG = "backend.modules.administracion.scripts.code_generator"
CRON = "backend.modules.administracion.utils.create_cron_job"
CHILE = pytz.timezone("Chile/Continental")


class FechaDiaSiguienteTest(unittest.TestCase):
    def test_manana_a_las_5_hora_de_chile_con_zona(self):
        fecha = code_generator.obtener_fecha_dia_siguiente()

        self.assertIsNotNone(fecha.tzinfo)
        self.assertEqual((fecha.hour, fecha.minute, fecha.second), (5, 0, 0))
        self.assertEqual(fecha.date(), datetime.now(CHILE).date() + timedelta(days=1))
        self.assertEqual(fecha.utcoffset(), CHILE.localize(datetime.combine(fecha.date(), fecha.time())).utcoffset())


@mock.patch(f"{CG}.get_current_job", return_value=mock.Mock(id="job-1"))
@mock.patch(f"{CG}.hilo_historico_cpat", return_value=200)
@mock.patch(f"{CRON}.agregar_tarea_programada_historico")
class TareaProgramadaHistoricoTest(unittest.TestCase):
    def test_programa_manana_antes_de_correr_el_historico(self, agregar, hilo, _job):
        orden = mock.Mock()
        agregar.side_effect = lambda **kw: orden.agregar()

        def correr_historico():
            orden.hilo()
            return 200

        hilo.side_effect = correr_historico

        self.assertEqual(code_generator.tarea_programada_historico(), 200)

        self.assertEqual([c[0] for c in orden.mock_calls], ["agregar", "hilo"])
        agregar.assert_called_once_with(excluir_id="job-1")

    def test_error_del_historico_se_propaga_y_manana_queda_programada(self, agregar, hilo, _job):
        hilo.side_effect = code_generator.ErrorHistorico("Error grave f_guardado_historico: boom;")

        with self.assertRaises(code_generator.ErrorHistorico):
            code_generator.tarea_programada_historico()

        agregar.assert_called_once()

    def test_si_no_se_puede_programar_igual_corre_y_termina_en_error(self, agregar, hilo, _job):
        agregar.side_effect = ConnectionError("redis caído")

        with self.assertLogs(CG, level="ERROR"), self.assertRaises(code_generator.ErrorHistorico) as error:
            code_generator.tarea_programada_historico()

        hilo.assert_called_once_with()
        self.assertIn("no se pudo programar la tarea del día siguiente", str(error.exception))


@mock.patch(f"{CG}.DbConnector")
class HiloHistoricoTest(unittest.TestCase):
    def preparar(self, db, resultado, aviso=None):
        cursor = db.return_value.__enter__.return_value
        avisos = ["NOTICE:  aviso viejo de otra consulta f_guardado_historico\n"]
        cursor.connection.notices = avisos
        cursor.execute.side_effect = lambda *a: avisos.append(aviso) if aviso else None
        cursor.fetchone.return_value = {"resultado": resultado}

    def test_200_es_exito(self, db):
        self.preparar(db, 200)

        self.assertEqual(code_generator.hilo_historico_cpat(), 200)

    def test_500_lanza_error_con_el_aviso_de_la_funcion(self, db):
        self.preparar(db, 500, "NOTICE:  Error grave f_guardado_historico: division by zero;\n")

        with self.assertRaises(code_generator.ErrorHistorico) as error:
            code_generator.hilo_historico_cpat()

        self.assertEqual(str(error.exception), "NOTICE:  Error grave f_guardado_historico: division by zero;")

    def test_500_sin_aviso_dice_lo_que_retorno(self, db):
        self.preparar(db, 500)

        with self.assertRaises(code_generator.ErrorHistorico) as error:
            code_generator.hilo_historico_cpat()

        self.assertEqual(str(error.exception), "historico.f_guardado_historico() retornó 500")


@mock.patch(f"{CRON}._cola_administracion")
@mock.patch(f"{CRON}.programar", return_value="job-nuevo")
@mock.patch(f"{CRON}.existe_tarea_programada_historico", return_value=None)
class AgregarTareaHistoricoTest(unittest.TestCase):
    def test_programa_manana_a_las_5_con_registro(self, existe, programar, cola):
        self.assertEqual(cron.agregar_tarea_programada_historico(excluir_id="job-1"), "job-nuevo")

        existe.assert_called_once_with(excluir_id="job-1")
        args, kwargs = programar.call_args
        cola_usada, fecha, funcion = args
        self.assertIs(cola_usada, cola.return_value)
        self.assertIs(funcion, code_generator.tarea_programada_historico)
        self.assertEqual((fecha.hour, fecha.minute), (5, 0))
        self.assertIsNotNone(fecha.tzinfo)
        self.assertEqual(kwargs["nombre_tarea"], "tarea_programada_historico")

    def test_no_crea_otra_si_ya_hay_una_programada(self, existe, programar, _cola):
        existe.return_value = "job-existente"

        self.assertEqual(cron.agregar_tarea_programada_historico(), "job-existente")
        programar.assert_not_called()

    def test_ejecucion_primera_vez_corre_ahora_con_registro(self, _existe, programar, cola):
        self.assertEqual(cron.ejecucion_primera_vez_historico(), "job-nuevo")

        args, kwargs = programar.call_args
        self.assertEqual(args, (cola.return_value, None, code_generator.tarea_programada_historico))
        self.assertEqual(kwargs["nombre_tarea"], "tarea_programada_historico")


class ExisteTareaHistoricoTest(unittest.TestCase):
    def test_busca_la_tarea_historico_sin_contar_la_excluida(self):
        otra = mock.Mock(id="b", func_name="backend.otro.modulo.funcion")
        historico = mock.Mock(id="c", func_name=cron.NOMBRE_FUNCION_HISTORICO)
        with (
            mock.patch(f"{CRON}._cola_administracion"),
            mock.patch(f"{CRON}.ScheduledJobRegistry") as registro,
            mock.patch(f"{CRON}.Job.fetch_many", return_value=[otra, None, historico]) as fetch_many,
        ):
            registro.return_value.get_job_ids.return_value = ["a", "b", "x", "c"]
            self.assertEqual(cron.existe_tarea_programada_historico(excluir_id="a"), "c")

        self.assertEqual(fetch_many.call_args.args[0], ["b", "x", "c"])

    def test_nombre_de_la_funcion_coincide_con_el_de_rq(self):
        funcion = code_generator.tarea_programada_historico
        self.assertEqual(f"{funcion.__module__}.{funcion.__qualname__}", cron.NOMBRE_FUNCION_HISTORICO)


@mock.patch(f"{CRON}.marcar_cancelada")
@mock.patch(f"{CRON}.Queue")
@mock.patch(f"{CRON}.get_redis")
class CancelacionTest(unittest.TestCase):
    def test_eliminar_por_id_marca_cancelada(self, _redis, queue, cancelada):
        respuesta = cron.eliminar_tarea_programada_por_id("job-1")

        queue.return_value.fetch_job.return_value.delete.assert_called_once_with()
        cancelada.assert_called_once_with("job-1")
        self.assertEqual(respuesta["status"], 200)

    def test_eliminar_por_id_inexistente_no_marca(self, _redis, queue, cancelada):
        queue.return_value.fetch_job.return_value = None

        self.assertEqual(cron.eliminar_tarea_programada_por_id("job-1")["status"], 400)
        cancelada.assert_not_called()

    def test_eliminar_tarea_de_periodo_marca_cancelada(self, _redis, queue, cancelada):
        self.assertTrue(cron.eliminar_tarea_programada_notificaciones("job-1"))

        cancelada.assert_called_once_with("job-1")

    def test_eliminar_tarea_de_periodo_inexistente_no_marca(self, _redis, queue, cancelada):
        queue.return_value.fetch_job.return_value = None

        self.assertTrue(cron.eliminar_tarea_programada_notificaciones("job-1"))
        cancelada.assert_not_called()


@mock.patch(f"{CG}.enviar_notificacion_programada", return_value=True)
@mock.patch(f"{CG}.emails_endpoints.EmailsEndpoints")
class NotificacionProgramadaTest(unittest.TestCase):
    def test_envia_a_los_correos_del_nivel(self, endpoints, enviar):
        endpoints.return_value.get.return_value = ([{"correo": "a@b.cl"}], 200)

        code_generator.llamada_servicio_notificaciones(3, "diciembre", 2)

        enviar.assert_called_once_with(notificacion_id=3, destinatarios=["a@b.cl"], mes="diciembre")

    def test_sin_correos_lanza_error(self, endpoints, enviar):
        endpoints.return_value.get.return_value = ([], 200)

        with self.assertRaises(code_generator.ErrorNotificacionProgramada):
            code_generator.llamada_servicio_notificaciones(3, "diciembre", 2)
        enviar.assert_not_called()

    def test_envio_fallido_lanza_error(self, endpoints, enviar):
        endpoints.return_value.get.return_value = ([{"correo": "a@b.cl"}], 200)
        enviar.return_value = False

        with self.assertRaises(code_generator.ErrorNotificacionProgramada):
            code_generator.llamada_servicio_notificaciones(3, "diciembre", 2)


if __name__ == "__main__":
    unittest.main()
