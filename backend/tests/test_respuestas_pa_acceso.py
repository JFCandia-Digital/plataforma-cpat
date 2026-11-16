import unittest
from unittest.mock import MagicMock, patch

from backend.modules.caracterizacion.bussines import formulario
from backend.modules.caracterizacion.bussines.formulario import institucion_de_pa, puede_ver_pa

# PA de la institución 30, hija del ministerio 100
PA = {"id_institucion": 30, "padre": 100}


class PuedeVerPaTest(unittest.TestCase):
    def test_admin_e_invitado_general_ven_todo(self):
        for perfil in (1, 6):
            self.assertTrue(puede_ver_pa(perfil, 99, PA))
            self.assertTrue(puede_ver_pa(perfil, None, PA))

    def test_invitado_ministerial_ve_su_ministerio(self):
        self.assertTrue(puede_ver_pa(7, 100, PA))
        self.assertTrue(puede_ver_pa(7, 30, {"id_institucion": 30, "padre": None}))
        self.assertFalse(puede_ver_pa(7, 200, PA))

    def test_demas_perfiles_solo_su_institucion(self):
        for perfil in (2, 3, 4, 5, 8):
            self.assertTrue(puede_ver_pa(perfil, 30, PA))
            self.assertFalse(puede_ver_pa(perfil, 31, PA))
            self.assertFalse(puede_ver_pa(perfil, 100, PA))

    def test_sin_oae_no_ve(self):
        for perfil in (2, 7, None):
            self.assertFalse(puede_ver_pa(perfil, None, PA))


class InstitucionDePaTest(unittest.TestCase):
    def test_pa_inexistente(self):
        cursor = MagicMock()
        cursor.fetchone.return_value = None
        conector = MagicMock()
        conector.return_value.__enter__.return_value = cursor
        with patch.object(formulario, "DbConnector", conector):
            self.assertIsNone(institucion_de_pa(123))
        sql = cursor.execute.call_args[0][0]
        self.assertIn('"procedimiento_administrativo"', sql)
        self.assertIn('"padre"', sql)


if __name__ == "__main__":
    unittest.main()
