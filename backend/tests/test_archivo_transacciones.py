import os
import sys
import unittest
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from backend.shared.archivo_transacciones import eliminar_archivo_transacciones, borrar_archivo  # noqa: E402
import importlib  # noqa: E402

# el paquete exporta la función eliminar con el mismo nombre que el módulo
eliminar_mod = importlib.import_module("backend.shared.archivo_transacciones.eliminar")

PERIODO_ABIERTO = ({"periodo_abierto": True}, 200)
PERIODO_CERRADO = ({"periodo_abierto": False}, 200)


class FakeCursor:
    def __init__(self, perfil=True, borrar=True, archivo="abc-123", hijas=()):
        self.perfil, self.borrar, self.archivo, self.hijas = perfil, borrar, archivo, hijas
        self.ejecutadas = []

    def execute(self, sql):
        self.ejecutadas.append(sql)

    def fetchall(self):
        sql = self.ejecutadas[-1]
        if '"usuarios_instituciones_perfiles"' in sql:
            return [{"perfil_id": 2}] if self.perfil else []
        if '"accesos"' in sql:
            return [] if self.borrar is None else [{"borrar": self.borrar}]
        if '"archivo_transacciones"' in sql:
            return [{"nombre_archivo": self.archivo}] if self.archivo else []
        if '"instituciones"' in sql:
            return [{"id": h} for h in self.hijas if f'"id"={h} ' in sql]
        return []

    @property
    def deletes(self):
        return [s for s in self.ejecutadas if s.startswith("DELETE")]


class EliminarTest(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.object(eliminar_mod, "estado_periodo_actual", return_value=PERIODO_ABIERTO)
        self.periodo = patcher.start()
        self.addCleanup(patcher.stop)

    def run_(self, cursor, rut=11, oae_header=5, perfil=2, oae_id=5):
        self.s3 = mock.Mock()
        return eliminar_archivo_transacciones(cursor, rut, oae_header, perfil, oae_id, s3=self.s3)

    def test_ok(self):
        c = FakeCursor()
        with mock.patch.dict(os.environ, {"S3_BUCKET_NAME": "bucket"}):
            resp, code = self.run_(c)
        self.assertEqual((resp, code), ({"message": ['"Se ha eliminado el registro"']}, 200))
        self.assertEqual(c.deletes, ['DELETE FROM "cpat"."archivo_transacciones" WHERE "oae"=5'])
        self.s3.delete_object.assert_called_once_with(Bucket="bucket", Key="transacciones/cargas/5/abc-123.xlsx")

    def test_perfil_no_coincide(self):
        resp, code = self.run_(FakeCursor(perfil=False))
        self.assertEqual(code, 403)
        self.assertIn("perfil", resp["message"])

    def test_admin_no_valida_perfil(self):
        c = FakeCursor(perfil=False)
        _, code = self.run_(c, perfil=1, oae_id=9)
        self.assertEqual(code, 200)
        self.assertFalse(any("usuarios_instituciones_perfiles" in s for s in c.ejecutadas))
        self.assertIn('"oae"=9', c.deletes[0])

    def test_sin_permiso_borrar(self):
        for borrar in (False, None):
            _, code = self.run_(FakeCursor(borrar=borrar))
            self.assertEqual(code, 403)

    def test_otra_oae(self):
        c = FakeCursor()
        resp, code = self.run_(c, oae_header=5, oae_id=6)
        self.assertEqual(code, 401)
        self.assertEqual(c.deletes, [])

    def test_invitado_general_cualquier_oae(self):
        c = FakeCursor()
        self.assertEqual(self.run_(c, perfil=6, oae_id=6)[1], 200)
        self.assertIn('"oae"=6', c.deletes[0])

    def test_invitado_ministerial_su_ministerio_y_sus_hijas(self):
        # F17: el perfil 7 (ministerio 5) actúa sobre su ministerio y sus hijas, no sobre cualquier oae
        c = FakeCursor()
        self.assertEqual(self.run_(c, perfil=7, oae_header=5, oae_id=5)[1], 200)
        c = FakeCursor(hijas=(6,))
        self.assertEqual(self.run_(c, perfil=7, oae_header=5, oae_id=6)[1], 200)
        self.assertIn('"oae"=6', c.deletes[0])
        self.assertTrue(any('"padre"=5' in sql for sql in c.ejecutadas))

    def test_invitado_ministerial_oae_ajena(self):
        c = FakeCursor(hijas=(6,))
        self.assertEqual(self.run_(c, perfil=7, oae_header=5, oae_id=9)[1], 401)
        self.assertEqual(c.deletes, [])

    def test_periodo_cerrado_no_borra(self):
        # F33: fuera de periodo, un no-admin no puede borrar el archivo enviado
        self.periodo.return_value = PERIODO_CERRADO
        c = FakeCursor()
        resp, code = self.run_(c)
        self.assertEqual(code, 423)
        self.assertEqual(c.deletes, [])
        self.s3.delete_object.assert_not_called()
        self.periodo.assert_called_once_with(5, "transacciones")

    def test_servicio_periodos_caido(self):
        self.periodo.side_effect = RuntimeError("bd caida")
        c = FakeCursor()
        _, code = self.run_(c)
        self.assertEqual(code, 503)
        self.assertEqual(c.deletes, [])

    def test_admin_no_valida_periodo(self):
        self.periodo.return_value = PERIODO_CERRADO
        _, code = self.run_(FakeCursor(), perfil=1)
        self.assertEqual(code, 200)
        self.periodo.assert_not_called()

    def test_purga_sin_validar_periodo(self):
        # _purge_transactions de caracterización purga sin importar el periodo
        self.periodo.return_value = PERIODO_CERRADO
        c = FakeCursor()
        _, code = eliminar_archivo_transacciones(c, 11, 5, 2, 5, s3=mock.Mock(), validar_periodo=False)
        self.assertEqual(code, 200)
        self.periodo.assert_not_called()

    def test_perfil_desconocido(self):
        self.assertEqual(self.run_(FakeCursor(), perfil=9)[1], 401)

    def test_sin_archivo(self):
        c = FakeCursor(archivo=None)
        resp, code = self.run_(c)
        self.assertEqual(code, 404)
        self.assertEqual(c.deletes, [])
        self.s3.delete_object.assert_not_called()

    def test_error_s3_igual_responde_200(self):
        c = FakeCursor()
        s3 = mock.Mock()
        s3.delete_object.side_effect = RuntimeError("s3 caido")
        _, code = eliminar_archivo_transacciones(c, 11, 5, 2, 5, s3=s3)
        self.assertEqual(code, 200)
        self.assertEqual(len(c.deletes), 1)

    def test_borrar_archivo_sin_archivo(self):
        s3 = mock.Mock()
        self.assertFalse(borrar_archivo(FakeCursor(archivo=None), 5, 11, s3=s3))
        s3.delete_object.assert_not_called()


if __name__ == "__main__":
    unittest.main()
