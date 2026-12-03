"""La lib archivo-transacciones genera el mismo SQL que transaccion para DELETE /transacciones/archivo."""

import os
import sys
import unittest
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# transactions <-> s3_actions es circular; la app entra por s3_actions.
from backend.modules.transaccion.functions import s3_actions  # noqa: E402,F401
from backend.modules.transaccion.functions.transactions import Transactions  # noqa: E402
from backend.shared.archivo_transacciones import eliminar_archivo_transacciones  # noqa: E402


class ArchivoTransaccionesParityTest(unittest.TestCase):
    """Compara el SQL que pasa por Transactions._db_conn con el que ejecuta la lib."""

    def sql_modulo(self, metodo, *args):
        capturadas = []

        def db_conn(queries, **_):
            capturadas.extend(queries)
            return [{"perfil_id": 2, "borrar": True, "nombre_archivo": "abc"}]

        with mock.patch.object(Transactions, "_db_conn", side_effect=db_conn):
            getattr(Transactions(), metodo)(*args)
        return capturadas[0]

    def sql_lib(self):
        ejecutadas = []
        cursor = mock.Mock()
        cursor.execute.side_effect = ejecutadas.append
        cursor.fetchall.side_effect = [[{"perfil_id": 2}], [{"borrar": True}], [{"nombre_archivo": "abc"}]]
        with mock.patch(
            "backend.shared.archivo_transacciones.eliminar.estado_periodo_actual",
            return_value=({"periodo_abierto": True}, 200),
        ):
            eliminar_archivo_transacciones(cursor, 11, 5, 2, 5, s3=mock.Mock())
        return ejecutadas

    def test_mismo_sql(self):
        perfil, permisos, select, delete = self.sql_lib()
        self.assertEqual(perfil, self.sql_modulo("valida_perfil", 11, 5, 2))
        self.assertEqual(select, self.sql_modulo("select_transaction_register", 5))
        self.assertEqual(delete, self.sql_modulo("delete_transaction_register", 5, 11))
        # la lib solo pide la columna borrar; el filtro es el mismo
        self.assertEqual(permisos.split(" FROM ")[1], self.sql_modulo("valida_permisos", 2).split(" FROM ")[1])


if __name__ == "__main__":
    unittest.main()
