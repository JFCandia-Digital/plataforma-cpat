import unittest

from backend.modules.administracion.validations.validate_users import validar_quitar_perfil


class ValidarQuitarPerfilTest(unittest.TestCase):
    def test_admin_quita_en_otra_oae(self):
        self.assertIsNone(validar_quitar_perfil("20", "3", "1", "10"))

    def test_admin_quita_perfil_administrador(self):
        self.assertIsNone(validar_quitar_perfil("20", "1", "1", "10"))

    def test_ctd_quita_en_su_oae(self):
        self.assertIsNone(validar_quitar_perfil("10", "3", "2", "10"))

    def test_ctd_no_quita_en_otra_oae(self):
        errores, status = validar_quitar_perfil("20", "3", "2", "10")
        self.assertEqual(status, 403)
        self.assertIn("oae_id", errores)

    def test_ctd_no_quita_perfil_administrador(self):
        errores, status = validar_quitar_perfil("10", "1", "2", "10")
        self.assertEqual(status, 403)
        self.assertIn("perfil_id", errores)

    def test_sin_header_oae(self):
        for oae in (None, "", "abc"):
            _, status = validar_quitar_perfil("10", "3", "3", oae)
            self.assertEqual(status, 403, oae)


if __name__ == "__main__":
    unittest.main()
