import unittest
from unittest.mock import MagicMock, patch

from backend.modules.caracterizacion.bussines import formulario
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


class PurgaTransaccionesTest(unittest.TestCase):
    """remove_procedimiento: a qué institución va la purga de transacciones."""

    def purga(self, perfil, oae_path, oae_pa):
        with (
            patch.object(formulario, "DbConnector", MagicMock()),
            patch.object(formulario, "is_rut_a_profile_id", return_value=False) as es_admin,
            patch.object(formulario, "check_pa_is_deleted", return_value=False),
            patch.object(formulario, "_search_transactional_channels") as buscar,
        ):
            formulario.remove_procedimiento(
                id_procedimiento=5,
                fecha_actualizacion="2026-11-02 10:00:00",
                rut=11111111,
                oae_id=oae_path,
                perfil_id=perfil,
                oae_pa=oae_pa,
            )
        return buscar.call_args[0][0], es_admin.call_args[0][1]

    def test_admin_purga_en_la_institucion_del_pa(self):
        # admin con sesión en la 10 elimina un PA de la 30: purga la 30, verifica admin en la 10
        self.assertEqual(self.purga(1, oae_path=10, oae_pa=30), (30, 10))

    def test_otros_perfiles_purgan_en_el_path(self):
        self.assertEqual(self.purga(2, oae_path=30, oae_pa=30), (30, 30))

    def test_sin_oae_pa_usa_el_path(self):
        self.assertEqual(self.purga(1, oae_path=10, oae_pa=None), (10, 10))


if __name__ == "__main__":
    unittest.main()
