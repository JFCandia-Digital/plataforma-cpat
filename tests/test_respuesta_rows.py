import os
import sys
import unittest
from datetime import datetime

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from cpat_api.modules.caracterizacion.utils.respuesta_rows import (
    map_respuesta_row,
    pregunta_id_from_row,
    tipo_procedimiento_from_row,
)


class RespuestaRowsTest(unittest.TestCase):
    def test_dict_row_keeps_json_metadata(self):
        row = {
            'id_procedimiento': 2092,
            'id_pregunta': 2,
            'id_alternativa': None,
            'metadata': '{"texto_libre": "x", "id_alternativas_escogidas": []}',
            'rut_creador': 1,
            'fecha_creacion': datetime(2020, 9, 12, 17, 15),
            'fecha_actualizacion': None,
            'indice': 0,
        }
        mapped = map_respuesta_row(row)
        self.assertEqual(mapped['id_pregunta'], 2)
        self.assertEqual(mapped['codigo_procedimiento'], 2092)
        self.assertEqual(mapped['metadata']['texto_libre'], 'x')
        self.assertTrue(isinstance(mapped['fecha_creacion'], str))

    def test_zip_of_dict_keys_is_not_used(self):
        """El bug: zip(legacy_keys, RealDictRow) dejaba metadata='metadata'."""
        row = {
            'id_procedimiento': 1,
            'id_pregunta': 3,
            'id_alternativa': 8,
            'metadata': '{"texto_libre": "ok"}',
            'rut_creador': 9,
            'fecha_creacion': None,
            'fecha_actualizacion': None,
            'indice': 1,
        }
        mapped = map_respuesta_row(row)
        self.assertNotEqual(mapped['metadata'], 'metadata')
        self.assertEqual(mapped['metadata']['texto_libre'], 'ok')
        self.assertEqual(pregunta_id_from_row(row), 3)

    def test_tuple_row_positional(self):
        row = (77, 4, None, '{"texto_libre": "t"}', 1, None, None, 0)
        mapped = map_respuesta_row(row)
        self.assertEqual(mapped['id_procedimiento'], 77)
        self.assertEqual(mapped['id_pregunta'], 4)
        self.assertEqual(pregunta_id_from_row(row), 4)

    def test_tipo_from_dict(self):
        self.assertEqual(tipo_procedimiento_from_row({'tipo_procedimiento': 'PT'}), 'PT')
        self.assertEqual(tipo_procedimiento_from_row(('PT',)), 'PT')


class SmokeBodyBindTest(unittest.TestCase):
    def test_formats_oae_and_list_bodies(self):
        from cpat_api.smoke import _format_json_body, _has_operate_body

        body = _format_json_body({'oae_id': '{oae}', 'nombre': 'x'}, {'oae': '578', 'rut': '', 'perfil': '', 'jwt': ''})
        self.assertEqual(body['oae_id'], '578')
        self.assertTrue(_has_operate_body(body))
        self.assertFalse(_has_operate_body({}))
        self.assertTrue(_has_operate_body([{'id_pregunta': 1}]))
        nested = _format_json_body(
            [{'metadata': {'oae': '{oae}'}}],
            {'oae': '10', 'rut': '', 'perfil': '', 'jwt': ''},
        )
        self.assertEqual(nested[0]['metadata']['oae'], '10')


if __name__ == '__main__':
    unittest.main()
