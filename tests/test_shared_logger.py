import os
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from backend.shared.logger import __version__  # noqa: E402


class SharedLoggerTest(unittest.TestCase):
    def test_version(self):
        self.assertEqual(__version__, '0.1.0')


if __name__ == '__main__':
    unittest.main()
