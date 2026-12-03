import unittest
from unittest.mock import MagicMock

import psycopg2.errors

from backend.modules.administracion.models.db_manager_users import DBUsersManager

PERFIL_AI = {"id": 3, "descripcion": "AI", "restricciones": 1}
PERFIL_CTD = {"id": 2, "descripcion": "CTD", "restricciones": 1}
INSERT_USUARIOS = 'INSERT INTO "cpat"."usuarios"'
UPDATE_USUARIOS = 'UPDATE "cpat"."usuarios"'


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


def crear(existe):
    """Corre DBUsersManager.post y devuelve el SQL ejecutado. Si existe, el INSERT en usuarios choca con el rut."""
    manager = DBUsersManager()
    manager._post_validations = MagicMock(return_value=({}, 200))
    manager.get_user_data = MagicMock(return_value={"correo": "nuevo@ejemplo.cl", "nombres": "Ana"})
    manager.get_profile_name = MagicMock(return_value={"nombre": "editor"})
    cursor = MagicMock()
    pendientes = [psycopg2.errors.UniqueViolation()] if existe else []

    def execute(sql):
        if pendientes and sql.startswith(INSERT_USUARIOS):
            raise pendientes.pop()

    cursor.execute.side_effect = execute
    body = {
        "rut": 22222222,
        "digito_verificador": "2",
        "nombres": "Ana",
        "apellidos": "Pérez",
        "correo": "nuevo@ejemplo.cl",
        "estado": True,
        "fecha_creacion": "2026-12-03 10:00:00",
        "fecha_actualizacion": "2026-12-03 10:00:00",
    }
    manager.post(cursor=cursor, body=body, oae_id=10, profile_id=4, headers={"rut": 11111111, "oae": 10})
    return [c.args[0] for c in cursor.execute.call_args_list]


class PostUsuarioExistenteTest(unittest.TestCase):
    """El GET no entrega el correo de un usuario de otra institución: el que se ingresa al sumarlo queda guardado."""

    def test_usuario_existente_actualiza_correo(self):
        updates = [sql for sql in crear(existe=True) if sql.startswith(UPDATE_USUARIOS)]
        self.assertEqual(len(updates), 1)
        self.assertIn("\"correo\"='nuevo@ejemplo.cl'", updates[0])
        self.assertIn('"estado"=true', updates[0])
        self.assertIn("\"fecha_actualizacion\"='2026-12-03 10:00:00'", updates[0])
        self.assertIn('"rut"=22222222', updates[0])

    def test_usuario_nuevo_no_actualiza(self):
        sqls = crear(existe=False)
        self.assertFalse([sql for sql in sqls if sql.startswith(UPDATE_USUARIOS)])
        self.assertTrue([sql for sql in sqls if sql.startswith(INSERT_USUARIOS)])


if __name__ == "__main__":
    unittest.main()
