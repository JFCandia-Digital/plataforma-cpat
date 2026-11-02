import unittest

from backend.modules.caracterizacion.bussines.formulario import puede_eliminar_pa

# PA de la institución 30
PA = {"id_institucion": 30, "padre": 100}


class PuedeEliminarPaTest(unittest.TestCase):
    def test_admin_elimina_en_cualquier_institucion(self):
        self.assertTrue(puede_eliminar_pa(1, 99, 99, PA))
        self.assertTrue(puede_eliminar_pa(1, None, 5, PA))

    def test_elimina_pa_de_su_institucion(self):
        for perfil in (2, 3, 4):
            self.assertTrue(puede_eliminar_pa(perfil, 30, 30, PA))

    def test_no_elimina_pa_de_otra_institucion(self):
        self.assertFalse(puede_eliminar_pa(2, 31, 31, PA))
        self.assertFalse(puede_eliminar_pa(7, 100, 100, PA))

    def test_path_con_otra_institucion(self):
        # PA propio, pero el oae del path dispararía la purga de transacciones en otra institución
        self.assertFalse(puede_eliminar_pa(2, 30, 31, PA))

    def test_sin_oae(self):
        self.assertFalse(puede_eliminar_pa(2, None, 30, PA))


if __name__ == "__main__":
    unittest.main()
