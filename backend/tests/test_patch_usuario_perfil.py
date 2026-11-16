import unittest
from unittest.mock import MagicMock

from backend.modules.administracion.models.db_manager_users import DBUsersManager
from backend.modules.administracion.validations.validate_users import validar_cambio_perfil

BODY = {"oae_id": 10, "perfil_id": 6, "a_perfil_id": 2}


class ValidarCambioPerfilTest(unittest.TestCase):
    def test_valido(self):
        self.assertIsNone(validar_cambio_perfil(BODY, "10"))

    def test_no_se_asigna_administrador(self):
        errores, status = validar_cambio_perfil({**BODY, "a_perfil_id": 1}, "10")
        self.assertEqual(status, 403)
        self.assertIn("a_perfil_id", errores)

    def test_solo_su_institucion(self):
        for oae_header in ("11", None, "", "abc"):
            errores, status = validar_cambio_perfil(BODY, oae_header)
            self.assertEqual(status, 403, oae_header)
            self.assertIn("oae_id", errores)


class PatchPerfilInexistenteTest(unittest.TestCase):
    def test_perfil_destino_inexistente_da_404_sin_update(self):
        cursor = MagicMock()
        # usuario existe, tiene la asignación actual, el perfil destino no existe
        cursor.fetchone.side_effect = [{"rut": 22222222}, {"rut": 22222222}, None]
        manager = DBUsersManager()
        manager.queries = MagicMock()

        response, status = manager.patch(cursor=cursor, rut=22222222, body={**BODY, "a_perfil_id": 99})

        self.assertEqual(status, 404)
        self.assertIn("perfil_id", response)
        manager.queries.update_query.assert_not_called()


if __name__ == "__main__":
    unittest.main()
