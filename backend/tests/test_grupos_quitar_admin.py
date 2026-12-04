"""
DELETE /grupos no quita el perfil Administrador si quien llama no es Administrador (hallazgo F16).
"""

import inspect
import unittest
from unittest.mock import MagicMock, patch

from flask import Flask

from backend.modules.administracion.models.db_manager_groups import DBGroupsManager
from backend.modules.administracion.routes import administracion as rutas


class DBGroupsManagerDeleteTest(unittest.TestCase):
    def borrar(self, perfil_id, perfil_header):
        manager = DBGroupsManager()
        manager.queries = MagicMock()
        cursor = MagicMock()
        cursor.fetchone.return_value = None  # corta en "no existe en el grupo" si pasa el control
        response, status = manager.delete(
            cursor=cursor, rut=22222222, perfil_id=perfil_id, headers={"oae": 10, "perfil": perfil_header}
        )
        return status, manager.queries

    def test_no_admin_no_quita_administrador(self):
        for perfil_id in (1, "1"):
            for perfil_header in (2, "3"):
                status, queries = self.borrar(perfil_id, perfil_header)
                self.assertEqual(status, 403, (perfil_id, perfil_header))
                queries.get_users_groups.assert_not_called()
                queries.delete_query.assert_not_called()

    def test_admin_quita_administrador(self):
        status, queries = self.borrar(1, 1)
        self.assertEqual(status, 404)  # pasó el control; el cursor simulado no encuentra al usuario
        queries.get_users_groups.assert_called_once()

    def test_no_admin_quita_otros_perfiles(self):
        status, _ = self.borrar(4, 2)
        self.assertEqual(status, 404)


class DeleteGroupMemberRouteTest(unittest.TestCase):
    def delete(self, perfil_id, perfil_header):
        app = Flask(__name__)
        handler = inspect.unwrap(rutas.delete_group_member)
        with (
            patch.object(rutas.groups_endpoints, "GroupsEndpoints") as endpoints,
            app.test_request_context(query_string={"rut": "22222222", "perfil_id": perfil_id}),
        ):
            response = app.make_response(handler({"oae": 10, "perfil": perfil_header, "rut": 11111111}))
        return response, endpoints

    def test_no_admin_rechazado_antes_de_la_bd(self):
        response, endpoints = self.delete("1", 2)
        self.assertEqual(response.status_code, 403)
        endpoints.assert_not_called()


if __name__ == "__main__":
    unittest.main()
