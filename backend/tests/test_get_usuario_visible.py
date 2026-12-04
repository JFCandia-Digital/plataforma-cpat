import unittest

from backend.modules.administracion.validations.validate_users import filtrar_usuario_visible

SOLICITANTE = 11111111
USUARIO = {
    "rut": 22222222,
    "digito_verificador": "5",
    "nombres": "Ana",
    "apellidos": "Pérez",
    "correo": "ana@x.cl",
    "estado": True,
    "fecha_creacion": "2026-01-01",
    "roles": [
        {"oae_id": 10, "oae": "Servicio A", "primer_ingreso": False, "perfiles": [{"perfil_id": 3}]},
        {"oae_id": 20, "oae": "Servicio B", "primer_ingreso": False, "perfiles": [{"perfil_id": 6}]},
    ],
}
# F24: sin correo, y solo para quien puede crear usuarios en equipo (CTD)
BASICOS = {"rut": 22222222, "digito_verificador": "5", "nombres": "Ana", "apellidos": "Pérez"}


def visible(perfil="2", oae="10", objetivo=22222222):
    return filtrar_usuario_visible(USUARIO, objetivo, SOLICITANTE, perfil, oae)


class FiltrarUsuarioVisibleTest(unittest.TestCase):
    def test_admin_ve_todo(self):
        self.assertEqual(visible(perfil="1", oae="99"), USUARIO)

    def test_propio_usuario_ve_todo_sin_headers(self):
        self.assertEqual(filtrar_usuario_visible(USUARIO, "11111111", SOLICITANTE, None, None), USUARIO)

    def test_misma_institucion_ve_solo_sus_roles(self):
        resultado = visible(oae="10")
        self.assertEqual([r["oae_id"] for r in resultado["roles"]], [10])
        self.assertEqual(resultado["estado"], True)

    def test_ctd_de_otra_institucion_ve_solo_basicos(self):
        self.assertEqual(visible(perfil="2", oae="30"), BASICOS)

    def test_ctd_sin_header_oae_ve_solo_basicos(self):
        for oae in (None, "", "abc"):
            self.assertEqual(visible(perfil="2", oae=oae), BASICOS, oae)

    def test_basicos_no_incluyen_correo(self):
        self.assertNotIn("correo", visible(perfil="2", oae="30"))

    def test_otros_perfiles_de_otra_institucion_no_ven_nada(self):
        # F24: invitados, editores y autoridades no enumeran usuarios de otras instituciones (la ruta responde 404)
        for perfil in ("3", "4", "5", "6", "7", "8", None, "abc"):
            self.assertIsNone(visible(perfil=perfil, oae="30"), perfil)

    def test_otros_perfiles_de_la_misma_institucion_ven_sus_roles(self):
        resultado = visible(perfil="8", oae="20")
        self.assertEqual([r["oae_id"] for r in resultado["roles"]], [20])

    def test_no_modifica_la_respuesta_original(self):
        visible(oae="10")
        self.assertEqual(len(USUARIO["roles"]), 2)


if __name__ == "__main__":
    unittest.main()
