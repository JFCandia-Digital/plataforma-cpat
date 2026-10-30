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


class SaveRespuestasTest(unittest.TestCase):
    def setUp(self):
        self.cursor = mock.MagicMock()

        @contextmanager
        def fake_connector(*args, **kwargs):
            yield self.cursor

        patches = [
            mock.patch.object(formulario, "DbConnector", fake_connector),
            mock.patch.object(formulario, "check_digital_channels"),
            mock.patch.object(formulario, "obtener_index_alternativa", return_value=1),
            mock.patch.object(formulario, "update_procedimiento_administrativo"),
            mock.patch.object(formulario, "actualiza_estado_formulario"),
            mock.patch.object(formulario, "update_fecha_procedimiento_administrativo"),
            mock.patch.object(formulario, "ejecutar_funcion_chequeo_digital"),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def _sql(self):
        return [str(c.args[0]) for c in self.cursor.execute.call_args_list]

    def _save(self, form, ids):
        with mock.patch.object(formulario, "get_ids_preguntas_by_type", return_value=ids):
            return formulario.save_respuestas(form, id_procedimiento=63180, rut=44444444, perfil_id=4, oae_id=219)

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


if __name__ == "__main__":
    unittest.main()
