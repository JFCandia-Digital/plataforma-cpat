import logging
import os
import sys
import unittest
from datetime import datetime, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
LIB = os.path.join(ROOT, 'libs', 'log-connector')
for path in (LIB, ROOT):
    if path not in sys.path:
        sys.path.insert(0, path)

try:
    import pytz
    import yaml  # noqa: F401  # lo pide log_connector al importar
except ImportError:
    pytz = None


@unittest.skipUnless(pytz, 'pytz/pyyaml viven en el venv Poetry del API, no en el python del host')
class LogConnectorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from log_connector import log_connector as lc

        cls.lc = lc

    def test_formatTime_uses_santiago(self):
        created = datetime(2026, 9, 14, 18, 0, tzinfo=timezone.utc).timestamp()

        class Rec:
            pass

        rec = Rec()
        rec.created = created
        out = logging.Formatter().formatTime(rec, '%Y-%m-%d %H:%M')
        expected = datetime.fromtimestamp(
            created, pytz.timezone('America/Santiago')
        ).strftime('%Y-%m-%d %H:%M')
        self.assertEqual(out, expected)

    def test_yaml_is_next_to_the_module(self):
        yaml_path = os.path.join(os.path.dirname(self.lc.__file__), 'log_config.yaml')
        self.assertTrue(os.path.isfile(yaml_path))


class LogConnectorFilesTest(unittest.TestCase):
    def test_library_landed_on_cert(self):
        base = os.path.join(ROOT, 'libs', 'log-connector', 'log_connector')
        self.assertTrue(os.path.isfile(os.path.join(base, 'log_connector.py')))
        self.assertTrue(os.path.isfile(os.path.join(base, 'log_config.yaml')))


if __name__ == '__main__':
    unittest.main()
