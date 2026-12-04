import unittest
from unittest.mock import MagicMock

from backend.modules.administracion.models.db_manager_users import DBUsersManager
from backend.modules.administracion.validations.validate_users import ValidateModUsers, validar_edicion_usuario

CTD = "11111111"
OBJETIVO = "22222222"
EN_SU_OAE = [{"oae_id": 10, "perfil_id": 3}]
MULTI_OAE = [{"oae_id": 10, "perfil_id": 3}, {"oae_id": 20, "perfil_id": 6}]


def validar(asignaciones, perfil="2", oae="10", estado=True, objetivo=OBJETIVO):
    return validar_edicion_usuario(asignaciones, objetivo, CTD, perfil, oae, estado)


class ValidarEdicionUsuarioTest(unittest.TestCase):
    def test_admin_edita_a_cualquiera(self):
        self.assertIsNone(validar([{"oae_id": 99, "perfil_id": 1}], perfil="1", oae="10", estado=False))

    def test_se_edita_a_si_mismo(self):
        # El front siempre manda estado=true (putUsers.service.js): la autoedición debe pasar
        self.assertIsNone(validar([{"oae_id": 99, "perfil_id": 6}], objetivo=int(CTD)))
        self.assertIsNone(validar([{"oae_id": 99, "perfil_id": 6}], objetivo=CTD))

    def test_no_cambia_su_propio_estado(self):
        # F27: sin el atajo de autoedición para estado (quien llama siempre está activo por el hook de app.py)
        for estado in (False, "false", None):
            errores, status = validar([{"oae_id": 99, "perfil_id": 6}], objetivo=CTD, estado=estado)
            self.assertEqual(status, 403, estado)
            self.assertIn("estado", errores)

    def test_estado_no_booleano(self):
        # F23: "false" no puede esquivar `estado is False`
        for estado in ("false", "f", 0, None):
            errores, status = validar(MULTI_OAE, estado=estado)
            self.assertEqual(status, 403, estado)
            self.assertIn("estado", errores)

    def test_usuario_de_su_oae(self):
        self.assertIsNone(validar(EN_SU_OAE))

    def test_usuario_de_otra_oae(self):
        errores, status = validar([{"oae_id": 20, "perfil_id": 3}])
        self.assertEqual(status, 403)
        self.assertIn("oae_id", errores)

    def test_no_modifica_administrador(self):
        errores, status = validar([{"oae_id": 10, "perfil_id": 1}])
        self.assertEqual(status, 403)
        self.assertIn("rut", errores)

    def test_no_desactiva_usuario_de_varias_oae(self):
        errores, status = validar(MULTI_OAE, estado=False)
        self.assertEqual(status, 403)
        self.assertIn("estado", errores)

    def test_edita_usuario_de_varias_oae_sin_desactivarlo(self):
        self.assertIsNone(validar(MULTI_OAE, estado=True))

    def test_desactiva_usuario_solo_de_su_oae(self):
        self.assertIsNone(validar(EN_SU_OAE, estado=False))

    def test_sin_header_oae(self):
        for oae in (None, "", "abc"):
            _, status = validar(EN_SU_OAE, oae=oae)
            self.assertEqual(status, 403, oae)


class ValidateModUsersTest(unittest.TestCase):
    """F23: update_user usa el body ya tipado por .load(), no el JSON crudo."""

    BODY = {"nombres": "a", "apellidos": "b", "correo": "c@d.cl", "estado": "false", "perfil_id": 2}

    def test_load_devuelve_booleano(self):
        for crudo, esperado in (("false", False), ("f", False), ("0", False), ("true", True), (True, True)):
            self.assertIs(ValidateModUsers().load({**self.BODY, "estado": crudo})["estado"], esperado, crudo)

    def test_desactivar_por_string_se_detecta_tras_load(self):
        cargado = ValidateModUsers().load(self.BODY)
        errores, status = validar(MULTI_OAE, estado=cargado["estado"])
        self.assertEqual(status, 403)
        self.assertIn("estado", errores)


class PutRechazadoTest(unittest.TestCase):
    def test_rechazo_no_actualiza(self):
        cursor = MagicMock()
        cursor.fetchone.return_value = {"rut": 22222222}
        cursor.fetchall.return_value = [{"oae_id": 20, "perfil_id": 3}]
        manager = DBUsersManager()
        manager.queries = MagicMock()
        body = {"nombres": "a", "apellidos": "b", "correo": "c@d.cl", "estado": True, "fecha_actualizacion": "x"}

        response, status = manager.put(
            cursor=cursor, rut=22222222, body=body, headers={"rut": 11111111, "perfil": "2", "oae": "10"}
        )

        self.assertEqual(status, 403)
        manager.queries.update_query.assert_not_called()


if __name__ == "__main__":
    unittest.main()
