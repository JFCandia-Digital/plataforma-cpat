import datetime
import os
import sys
import unittest
from contextlib import contextmanager
from unittest import mock

from psycopg2.extras import RealDictRow

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from backend.modules.caracterizacion.bussines import formulario


def _respuesta(id_pregunta, alternativas=(262,)):
    return {
        "id_pregunta": id_pregunta,
        "rut_creador": 44444444,
        "indice": 1,
        "is_complete": False,
        "metadata": {"id_alternativas_escogidas": list(alternativas), "texto_libre": "x"},
    }


def _row(**values):
    row = RealDictRow()
    row.update(values)
    return row


class GetIdsPreguntasByTypeTest(unittest.TestCase):
    def test_lee_filas_real_dict(self):
        def fake_execute(query, many=False):
            if many:
                return [_row(id_pregunta=2), _row(id_pregunta=3)]
            return _row(tipo_procedimiento="PA")

        with mock.patch.object(formulario, "execute_query", side_effect=fake_execute):
            self.assertEqual(formulario.get_ids_preguntas_by_type(63180), [2, 3])

    def test_procedimiento_inexistente(self):
        with mock.patch.object(formulario, "execute_query", return_value=None):
            self.assertEqual(formulario.get_ids_preguntas_by_type(63180), [])


class _SaveRespuestasBase(unittest.TestCase):
    def setUp(self):
        self.cursor = mock.MagicMock()

        @contextmanager
        def fake_connector(*args, **kwargs):
            yield self.cursor

        patches = [
            mock.patch.object(formulario, "DbConnector", fake_connector),
            mock.patch.object(formulario, "check_digital_channels", return_value=False),
            mock.patch.object(formulario, "obtener_index_alternativa", return_value=1),
            mock.patch.object(formulario, "update_procedimiento_administrativo"),
            mock.patch.object(formulario, "actualiza_estado_formulario"),
            mock.patch.object(formulario, "update_fecha_procedimiento_administrativo"),
            mock.patch.object(formulario, "get_fecha_procedimiento_administrativo"),
            mock.patch.object(formulario, "ejecutar_funcion_chequeo_digital"),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        purge = mock.patch.object(formulario, "_purge_transactions")
        self.purge = purge.start()
        self.addCleanup(purge.stop)

    def _sql(self):
        return [str(c.args[0]) for c in self.cursor.execute.call_args_list]

    def _save(self, form, ids, perfil_id=4):
        with mock.patch.object(formulario, "get_ids_preguntas_by_type", return_value=ids):
            return formulario.save_respuestas(
                form, id_procedimiento=63180, rut=44444444, perfil_id=perfil_id, oae_id=219
            )


class SaveRespuestasTest(_SaveRespuestasBase):
    def test_sin_preguntas_no_borra(self):
        result = self._save([_respuesta(2)], ids=[])
        self.assertIn("error", result)
        self.cursor.execute.assert_not_called()

    def test_ninguna_respuesta_del_registro_hace_rollback(self):
        result = self._save([_respuesta(2)], ids=[3])
        self.assertIn("error", result)
        sql = self._sql()
        self.assertEqual(sql[-1], "ROLLBACK")
        self.assertNotIn("COMMIT", sql)

    def test_error_en_insert_revierte_el_delete(self):
        def execute(query, *args):
            if query.startswith("INSERT"):
                raise RuntimeError("falla insert")

        self.cursor.execute.side_effect = execute
        result = self._save([_respuesta(2)], ids=[2])
        self.assertIn("error", result)
        sql = self._sql()
        self.assertTrue(any(q.startswith("DELETE") for q in sql))
        self.assertEqual(sql[-1], "ROLLBACK")
        self.assertNotIn("COMMIT", sql)

    def test_guardado_normal_en_una_transaccion(self):
        result = self._save([_respuesta(2), _respuesta(3, (263,))], ids=[2, 3])
        self.assertIn("success", result)
        sql = self._sql()
        self.assertEqual(sql[0], "BEGIN")
        self.assertTrue(sql[1].startswith("DELETE"))
        self.assertEqual(sum(q.startswith("INSERT") for q in sql), 2)
        self.assertEqual(sql[-1], "COMMIT")
        self.purge.assert_not_called()

    def test_no_administrador_actualiza_la_fecha_del_procedimiento(self):
        for perfil_id in (2, 3, 4):
            formulario.update_fecha_procedimiento_administrativo.reset_mock()
            self.assertIn("success", self._save([_respuesta(2)], ids=[2], perfil_id=perfil_id))
            formulario.update_fecha_procedimiento_administrativo.assert_called_once()
            self.assertEqual(formulario.update_fecha_procedimiento_administrativo.call_args.args[1], 63180)

    def test_administrador_no_actualiza_la_fecha_y_devuelve_la_anterior(self):
        anterior = datetime.datetime(2026, 10, 1, 9, 0, 0)
        formulario.get_fecha_procedimiento_administrativo.return_value = {
            "success": True,
            "fecha_actualizacion": anterior,
        }
        result = self._save([_respuesta(2)], ids=[2], perfil_id=formulario.PERFIL_ADMIN_ID)
        self.assertIn("success", result)
        self.assertEqual(result["fecha_actualizacion"], "2026-10-01T09:00:00")
        self.assertEqual(self._sql()[-1], "COMMIT")
        formulario.update_fecha_procedimiento_administrativo.assert_not_called()
        self.assertEqual(formulario.get_fecha_procedimiento_administrativo.call_args.args[1], 63180)

    def test_guardado_devuelve_fecha_actualizacion(self):
        fecha = datetime.datetime(2026, 11, 25, 10, 30, 15)
        formulario.update_fecha_procedimiento_administrativo.return_value = {
            "success": True,
            "fecha_actualizacion": fecha,
        }
        result = self._save([_respuesta(2)], ids=[2])
        self.assertEqual(result["fecha_actualizacion"], "2026-11-25T10:30:15")

    def test_sin_fecha_devuelve_none(self):
        formulario.update_fecha_procedimiento_administrativo.return_value = {"error": "falla"}
        result = self._save([_respuesta(2)], ids=[2])
        self.assertIn("success", result)
        self.assertIsNone(result["fecha_actualizacion"])


class UpdateFechaProcedimientoTest(unittest.TestCase):
    def test_devuelve_la_fecha_guardada_en_bd(self):
        fecha = datetime.datetime(2026, 11, 25, 10, 30, 15)
        cursor = mock.MagicMock()
        cursor.fetchone.return_value = _row(fecha_actualizacion=fecha)
        result = formulario.update_fecha_procedimiento_administrativo(cursor, 63180, "2026-11-25T10:30:15+03:00")
        self.assertEqual(result, {"success": True, "fecha_actualizacion": fecha})
        self.assertIn("RETURNING", cursor.execute.call_args.args[0])


class GetFechaProcedimientoTest(unittest.TestCase):
    def test_lee_la_fecha_sin_modificarla(self):
        fecha = datetime.datetime(2026, 10, 1, 9, 0, 0)
        cursor = mock.MagicMock()
        cursor.fetchone.return_value = _row(fecha_actualizacion=fecha)
        result = formulario.get_fecha_procedimiento_administrativo(cursor, 63180)
        self.assertEqual(result, {"success": True, "fecha_actualizacion": fecha})
        sql = cursor.execute.call_args.args[0]
        self.assertTrue(sql.startswith("SELECT"))
        self.assertIn('"id"=63180', sql)


class PurgaTransaccionesTrasCommitTest(_SaveRespuestasBase):
    """A-04: la planilla de transacciones solo se borra si el cambio de canales quedó guardado."""

    def setUp(self):
        super().setUp()
        formulario.check_digital_channels.return_value = True

    def test_falla_insert_no_purga(self):
        def execute(query, *args):
            if query.startswith("INSERT"):
                raise RuntimeError("falla insert")

        self.cursor.execute.side_effect = execute
        result = self._save([_respuesta(2)], ids=[2])
        self.assertIn("error", result)
        self.assertEqual(self._sql()[-1], "ROLLBACK")
        self.purge.assert_not_called()

    def test_fecha_creacion_invalida_no_purga(self):
        respuesta = _respuesta(2)
        respuesta["fecha_creacion"] = "03-11-2026"
        result = self._save([respuesta], ids=[2])
        self.assertIn("error", result)
        self.assertNotIn("COMMIT", self._sql())
        self.purge.assert_not_called()

    def test_ninguna_respuesta_del_registro_no_purga(self):
        result = self._save([_respuesta(2)], ids=[3])
        self.assertIn("error", result)
        self.purge.assert_not_called()

    def test_guardado_correcto_purga_despues_del_commit(self):
        orden = mock.Mock()
        self.cursor.execute.side_effect = lambda query, *a: orden.execute(query)
        self.purge.side_effect = lambda **kw: orden.purge(**kw)
        result = self._save([_respuesta(2)], ids=[2])
        self.assertIn("success", result)
        self.purge.assert_called_once_with(oae_id=219, rut=44444444, perfil_id=4)
        nombres = [c[0] for c in orden.mock_calls]
        commit = orden.mock_calls.index(mock.call.execute("COMMIT"))
        self.assertLess(commit, nombres.index("purge"))


class CheckDigitalChannelsTest(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(formulario, "obtener_id_pregunta_canales", return_value=27)
        p.start()
        self.addCleanup(p.stop)
        purge = mock.patch.object(formulario, "_purge_transactions")
        self.purge = purge.start()
        self.addCleanup(purge.stop)

    def _check(self, nuevas, anteriores):
        cursor = mock.MagicMock()
        cursor.fetchall.return_value = [_row(id_alternativa=a, id_institucion=219) for a in anteriores]
        return formulario.check_digital_channels(cursor, [_respuesta(27, nuevas)], 63180)

    def test_seleccion_distinta(self):
        self.assertTrue(self._check((101, 102), (101,)))
        self.purge.assert_not_called()

    def test_misma_seleccion_en_otro_orden(self):
        self.assertFalse(self._check((102, 101), (101, 102)))
        self.purge.assert_not_called()


if __name__ == "__main__":
    unittest.main()
