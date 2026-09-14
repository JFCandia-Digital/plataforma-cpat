import os
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from cpat_api.modules.reporte.utils.statistics_rows import index_or_none, tipo_pa_label


class StatisticsRowsTest(unittest.TestCase):
    def test_none_tipo_does_not_replace(self):
        self.assertIsNone(tipo_pa_label(None))
        self.assertIsNone(tipo_pa_label(''))
        self.assertIsNone(tipo_pa_label(12))

    def test_pa_label_shortens_procedimiento(self):
        self.assertEqual(
            tipo_pa_label('Procedimiento administrativo de función común'),
            'PA de función común',
        )

    def test_index_or_none_missing_is_none_not_valueerror(self):
        self.assertEqual(index_or_none(['a', 'b'], 'b'), 1)
        self.assertIsNone(index_or_none(['a'], 'z'))
        self.assertIsNone(index_or_none(['a'], None))
