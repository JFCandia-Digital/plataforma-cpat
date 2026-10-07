import os
import sys
import unittest
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from flask import Flask  # noqa: E402

from backend.shared.periodos import consulta, SIN_PREGUNTAS  # noqa: E402

ABIERTO = {'periodo_id': 7, 'periodo_abierto': True, 'preguntas_habilitadas': [1, 2], 'estado': 'En proceso'}


class ConsultaTest(unittest.TestCase):
    def patch(self, retorno=None, error=None):
        m = mock.patch.object(consulta, 'obtener_estado_periodo',
                              return_value=retorno, side_effect=error)
        self.addCleanup(m.stop)
        return m.start()

    def test_oae_invalido_no_consulta(self):
        m = self.patch()
        for oae in (None, 'undefined', ''):
            self.assertEqual(consulta.estado_periodo_actual(oae, 'transacciones')[1], 400)
            self.assertEqual(consulta.preguntas_habilitadas_actuales(oae), SIN_PREGUNTAS)
        m.assert_not_called()

    def test_reenvia_headers_de_la_peticion(self):
        m = self.patch((ABIERTO, 200))
        app = Flask(__name__)
        with app.test_request_context(headers={'rut': '11', 'oae': '5', 'perfil': '2'}):
            consulta.estado_periodo_actual('5', 'caracterizacion')
        args, kwargs = m.call_args
        self.assertEqual(args, (5, 'caracterizacion'))
        self.assertEqual(kwargs['rut'], '11')
        self.assertEqual(kwargs['headers'].get('perfil'), '2')

    def test_sin_peticion_no_manda_headers(self):
        m = self.patch((ABIERTO, 200))
        consulta.estado_periodo_actual(5, 'caracterizacion')
        self.assertEqual(m.call_args.kwargs, {})

    def test_preguntas_ok(self):
        self.patch((ABIERTO, 200))
        self.assertEqual(consulta.preguntas_habilitadas_actuales(5), ABIERTO)

    def test_preguntas_default(self):
        casos = [
            ({'oae_id': ['x']}, 404),
            ({'periodo_abierto': True, 'periodo_id': 7}, 200),  # modulo transacciones
        ]
        for retorno in casos:
            self.patch(retorno)
            self.assertEqual(consulta.preguntas_habilitadas_actuales(5), SIN_PREGUNTAS)
        self.patch(error=RuntimeError('db caida'))
        self.assertEqual(consulta.preguntas_habilitadas_actuales(5), SIN_PREGUNTAS)

    def test_default_no_se_comparte(self):
        self.patch(({}, 404))
        consulta.preguntas_habilitadas_actuales(5)['periodo_id'] = 99
        self.assertEqual(SIN_PREGUNTAS['periodo_id'], 0)


if __name__ == '__main__':
    unittest.main()
