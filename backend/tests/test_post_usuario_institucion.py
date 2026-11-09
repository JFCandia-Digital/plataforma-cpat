import unittest
from unittest.mock import MagicMock

from backend.modules.administracion.models.db_manager_users import DBUsersManager

PERFIL_AI = {"id": 3, "descripcion": "AI", "restricciones": 1}
PERFIL_CTD = {"id": 2, "descripcion": "CTD", "restricciones": 1}


def validar(perfil_creador, perfil_destino, oae_destino, oae_creador=10):
    manager = DBUsersManager()
    manager.queries = MagicMock()
    manager._profile_oae_exists = MagicMock(return_value=(perfil_destino, 200))
    manager._check_profile_restrictions = MagicMock(return_value=({}, 200))
    cursor = MagicMock()
    cursor.fetchone.return_value = perfil_creador
    return manager._post_validations(
        cursor=cursor,
        rut=22222222,
        oae_id=oae_destino,
        profile_id=perfil_destino["id"],
        rut_creator=11111111,
        oae_creator=oae_creador,
    )


class PostUsuarioInstitucionTest(unittest.TestCase):
    def test_ctd_no_crea_en_otra_institucion(self):
        response, status = validar({"id": 2, "descripcion": "CTD"}, PERFIL_AI, oae_destino=20)
        self.assertEqual(status, 403)
        self.assertIn("oae_id", response)

    def test_ctd_crea_en_su_institucion(self):
        self.assertEqual(validar({"id": 2, "descripcion": "CTD"}, PERFIL_AI, oae_destino=10), ({}, 200))

    def test_oae_como_texto_del_header(self):
        self.assertEqual(
            validar({"id": 2, "descripcion": "CTD"}, PERFIL_AI, oae_destino=10, oae_creador="10"), ({}, 200)
        )

    def test_admin_crea_en_cualquier_institucion(self):
        self.assertEqual(validar({"id": 1, "descripcion": "Admin"}, PERFIL_AI, oae_destino=20), ({}, 200))

    def test_ctd_perfil_no_permitido_sigue_en_401(self):
        _, status = validar({"id": 2, "descripcion": "CTD"}, PERFIL_CTD, oae_destino=10)
        self.assertEqual(status, 401)


if __name__ == "__main__":
    unittest.main()
