import os
import sys
import unittest

from rq.defaults import DEFAULT_WORKER_TTL

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from backend.worker_health import VENTANA_SEGUNDOS  # noqa: E402


class WorkerHealthTest(unittest.TestCase):
    def test_la_ventana_cubre_el_blpop_idle(self):
        # dequeue_timeout = worker_ttl - 15. Si la ventana es menor, el
        # liveness mata al worker en el primer ciclo sin jobs.
        self.assertGreater(VENTANA_SEGUNDOS, DEFAULT_WORKER_TTL - 15)


if __name__ == "__main__":
    unittest.main()
