import unittest
from unittest.mock import MagicMock

from backend.modules.administracion.models.db_manager_users import DBUsersManager
from marshmallow import ValidationError

from backend.modules.administracion.validations.validate_users import ValidateModUserProfile, validar_cambio_perfil

BODY = {"oae_id": 10, "perfil_id": 6, "a_perfil_id": 2}
# Cambio que un CTD sí puede hacer: Editor -> Autoridad Institucional en su institución
BODY_CTD = {"oae_id": 10, "perfil_id": 4, "a_perfil_id": 3}
CTD = "11111111"
OBJETIVO = "22222222"


def validar(body=BODY_CTD, oae="10", perfil="2", objetivo=OBJETIVO, solicitante=CTD):
    return validar_cambio_perfil(body, oae, perfil_header=perfil, rut_objetivo=objetivo, rut_solicitante=solicitante)


class ValidarCambioPerfilTest(unittest.TestCase):
    def test_valido(self):
        self.assertIsNone(validar())

    def test_admin_asigna_cualquier_perfil_no_admin(self):
        for a_perfil in (2, 3, 4, 5, 6, 7, 8):
            self.assertIsNone(validar({**BODY, "a_perfil_id": a_perfil}, perfil="1"), a_perfil)

    def test_no_se_asigna_administrador(self):
        for perfil in ("1", "2"):
            errores, status = validar({**BODY, "a_perfil_id": 1}, perfil=perfil)
            self.assertEqual(status, 403)
            self.assertIn("a_perfil_id", errores)

    def test_solo_su_institucion(self):
        for oae_header in ("11", None, "", "abc"):
            errores, status = validar(oae=oae_header)
            self.assertEqual(status, 403, oae_header)
            self.assertIn("oae_id", errores)

    def test_sin_perfil_header(self):
        for perfil in (None, "", "abc"):
            errores, status = validar(perfil=perfil)
            self.assertEqual(status, 403, perfil)
            self.assertIn("perfil", errores)

    def test_no_admin_no_asigna_perfiles_globales(self):
        # F5: IG (6), IM (7), EI (5) y CTD (2) solo los asigna el Administrador
        for a_perfil in (2, 5, 6, 7):
            errores, status = validar({**BODY_CTD, "a_perfil_id": a_perfil})
            self.assertEqual(status, 403, a_perfil)
            self.assertIn("a_perfil_id", errores)

    def test_no_admin_asigna_ai_editor_invitado_institucional(self):
        for a_perfil in (3, 4, 8):
            self.assertIsNone(validar({**BODY_CTD, "a_perfil_id": a_perfil}), a_perfil)

    def test_no_admin_no_degrada_administrador(self):
        # F26: la fila (rut, oae, 1) de un Administrador no la toca un no-admin
        errores, status = validar({**BODY_CTD, "perfil_id": 1, "a_perfil_id": 8})
        self.assertEqual(status, 403)
        self.assertIn("perfil_id", errores)

    def test_no_admin_no_cambia_su_propio_perfil(self):
        for objetivo in (CTD, int(CTD)):
            errores, status = validar(objetivo=objetivo)
            self.assertEqual(status, 403)
            self.assertIn("rut", errores)


class ValidateModUserProfileTest(unittest.TestCase):
    """F1: el schema estricto impide que "1" esquive la regla `a_perfil_id == 1` y llegue al UPDATE."""

    def test_rechaza_tipos_no_enteros(self):
        for valor in ("1", True, 1.0, "abc", None):
            with self.assertRaises(ValidationError, msg=repr(valor)):
                ValidateModUserProfile().load({**BODY, "a_perfil_id": valor})
            self.assertIn("a_perfil_id", ValidateModUserProfile().validate({**BODY, "a_perfil_id": valor}))

    def test_rechaza_strings_en_todos_los_campos(self):
        for campo in ("oae_id", "perfil_id", "a_perfil_id"):
            self.assertIn(campo, ValidateModUserProfile().validate({**BODY, campo: str(BODY[campo])}))

    def test_acepta_enteros(self):
        self.assertEqual(ValidateModUserProfile().load(BODY), BODY)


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
