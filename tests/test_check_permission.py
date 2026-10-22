import unittest
from unittest.mock import MagicMock, patch

from flask import Flask

from backend.shared.error_handler.http_errors import http_for_uncaught
from backend.shared.check_permission import CheckPermission, check_permission
from backend.shared.constantes import ModuleEnum, PermissionEnum

HEADERS = {'Perfil': '1', 'Oae': '10', 'Rut': '11111111', 'Current-path': '/management/contents?tab=1#x'}


def make_app(register=True):
    app = Flask(__name__)
    if register:
        CheckPermission(app)

    @app.errorhandler(Exception)
    def handle(e):
        return http_for_uncaught(e) or (str(e), 500)

    @app.route('/gestion', methods=['DELETE'])
    @check_permission(PermissionEnum.DELETE, ModuleEnum.MANAGEMENT)
    def gestion():
        return {'ok': True}, 200

    @app.route('/textos')
    @check_permission(PermissionEnum.READ_ALL, (ModuleEnum.HOME, 'management'), default_module=ModuleEnum.HOME)
    def textos():
        return {'ok': True}, 200

    @app.route('/cabecera')
    @check_permission(PermissionEnum.READ_ALL, (ModuleEnum.HOME, ModuleEnum.RECORDS),
                      fallback_module=ModuleEnum.HOME)
    def cabecera():
        return {'ok': True}, 200

    return app


def db_returning(record):
    cursor = MagicMock()
    cursor.fetchone.return_value = record
    db = MagicMock()
    db.return_value.__enter__.return_value = cursor
    return db, cursor


class CheckPermissionTest(unittest.TestCase):
    def call(self, path='/gestion', method='delete', headers=HEADERS, record=None, register=True):
        db, cursor = db_returning(record)
        with patch('backend.shared.check_permission.check_permission.DbConnector', db):
            client = make_app(register).test_client()
            response = getattr(client, method)(path, headers=headers)
        return response, cursor

    def test_permiso_concedido(self):
        response, cursor = self.call(record={'has_access': True})
        self.assertEqual(response.status_code, 200)
        query, params = cursor.execute.call_args.args
        self.assertEqual(params['url_path'], 'management')
        self.assertEqual(params['rut'], '11111111')

    def test_permiso_denegado(self):
        response, _ = self.call(record={'has_access': False})
        self.assertEqual(response.status_code, 403)

    def test_permiso_nulo_o_sin_fila(self):
        self.assertEqual(self.call(record={'has_access': None})[0].status_code, 403)
        self.assertEqual(self.call(record=None)[0].status_code, 403)

    def test_faltan_headers(self):
        headers = {k: v for k, v in HEADERS.items() if k != 'Perfil'}
        response, cursor = self.call(headers=headers, record={'has_access': True})
        self.assertEqual(response.status_code, 403)
        cursor.execute.assert_not_called()

    def test_headers_no_numericos(self):
        response, cursor = self.call(headers={**HEADERS, 'Oae': 'undefined'}, record={'has_access': True})
        self.assertEqual(response.status_code, 403)
        cursor.execute.assert_not_called()

    def test_sin_current_path_ya_no_salta_la_validacion(self):
        headers = {k: v for k, v in HEADERS.items() if k != 'Current-path'}
        response, cursor = self.call(headers=headers, record={'has_access': True})
        self.assertEqual(response.status_code, 403)
        cursor.execute.assert_not_called()

    def test_modulo_fuera_de_la_lista(self):
        response, cursor = self.call(headers={**HEADERS, 'Current-path': '/resources'}, record={'has_access': True})
        self.assertEqual(response.status_code, 403)
        cursor.execute.assert_not_called()

    def test_default_module_sin_current_path(self):
        headers = {k: v for k, v in HEADERS.items() if k != 'Current-path'}
        response, cursor = self.call('/textos', 'get', headers, {'has_access': True})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(cursor.execute.call_args.args[1]['url_path'], 'home')

    def test_current_path_tiene_prioridad_sobre_default(self):
        response, cursor = self.call('/textos', 'get', HEADERS, {'has_access': True})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(cursor.execute.call_args.args[1]['url_path'], 'management')

    def test_extension_no_registrada_no_deja_pasar(self):
        response, _ = self.call(record={'has_access': True}, register=False)
        self.assertEqual(response.status_code, 500)

    def test_error_de_bd_es_500(self):
        db, cursor = db_returning(None)
        cursor.execute.side_effect = Exception('db caída')
        with patch('backend.shared.check_permission.check_permission.DbConnector', db):
            response = make_app().test_client().delete('/gestion', headers=HEADERS)
        self.assertEqual(response.status_code, 500)

    def test_fallback_module_para_pantalla_fuera_de_la_lista(self):
        headers = {**HEADERS, 'Current-path': '/settings'}
        response, cursor = self.call('/cabecera', 'get', headers, {'has_access': True})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(cursor.execute.call_args.args[1]['url_path'], 'home')

    def test_fallback_module_no_cambia_modulo_permitido(self):
        headers = {**HEADERS, 'Current-path': '/records'}
        response, cursor = self.call('/cabecera', 'get', headers, {'has_access': True})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(cursor.execute.call_args.args[1]['url_path'], 'records')

    def test_fallback_module_sigue_validando_permiso(self):
        headers = {**HEADERS, 'Current-path': '/settings'}
        response, _ = self.call('/cabecera', 'get', headers, {'has_access': False})
        self.assertEqual(response.status_code, 403)

    def test_fallback_module_no_reemplaza_current_path_faltante(self):
        headers = {k: v for k, v in HEADERS.items() if k != 'Current-path'}
        response, cursor = self.call('/cabecera', 'get', headers, {'has_access': True})
        self.assertEqual(response.status_code, 403)
        cursor.execute.assert_not_called()

    def test_fallback_module_debe_estar_en_modules(self):
        with self.assertRaises(ValueError):
            check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT, fallback_module=ModuleEnum.HOME)

    def test_module_from_path(self):
        self.assertEqual(CheckPermission.module_from_path('/home?x=1'), 'home')
        self.assertEqual(CheckPermission.module_from_path('/management/contents#a'), 'management')
        self.assertIsNone(CheckPermission.module_from_path('/'))
        self.assertEqual(CheckPermission.module_from_path('/statistics?oae=1'), 'statistics')
        self.assertIsNone(CheckPermission.module_from_path(None))

    def test_default_module_debe_estar_en_modules(self):
        with self.assertRaises(ValueError):
            check_permission(PermissionEnum.READ_ALL, ModuleEnum.MANAGEMENT, default_module=ModuleEnum.HOME)

    def test_modulo_inexistente_falla_al_decorar(self):
        with self.assertRaises(ValueError):
            check_permission(PermissionEnum.READ_ALL, ('management', 'managment'))
        with self.assertRaises(ValueError):
            check_permission(PermissionEnum.READ_ALL, 'gestion')



class SelfParamTest(unittest.TestCase):
    """self_param compara el rut de la ruta con la identidad del JWT, no con el header."""

    def setUp(self):
        from flask_jwt_extended import JWTManager, create_access_token, jwt_required

        app = Flask(__name__)
        app.config['JWT_SECRET_KEY'] = 'clave-de-prueba-de-al-menos-32-bytes'
        JWTManager(app)
        CheckPermission(app)

        @app.errorhandler(Exception)
        def handle(e):
            return http_for_uncaught(e) or (str(e), 500)

        @app.route('/personas/<rut>')
        @jwt_required(optional=True)
        @check_permission(PermissionEnum.READ_ALL, ModuleEnum.TEAM, self_param='rut')
        def persona(rut):
            return {'rut': rut}, 200

        self.app = app
        with app.app_context():
            self.token = create_access_token(identity='11111111')

    def get(self, rut, headers, record=None):
        db, cursor = db_returning(record)
        with patch('backend.shared.check_permission.check_permission.DbConnector', db):
            response = self.app.test_client().get(f'/personas/{rut}', headers=headers)
        return response, cursor

    def auth(self, **extra):
        return {'Authorization': f'Bearer {self.token}', **extra}

    def test_consulta_propia_sin_perfil_ni_oae(self):
        response, cursor = self.get('11111111', self.auth(Rut='11111111'))
        self.assertEqual(response.status_code, 200)
        cursor.execute.assert_not_called()

    def test_otro_rut_sin_headers(self):
        response, cursor = self.get('22222222', self.auth(Rut='11111111'))
        self.assertEqual(response.status_code, 403)
        cursor.execute.assert_not_called()

    def test_otro_rut_con_permiso(self):
        headers = self.auth(**{**HEADERS, 'Current-path': '/team'})
        response, cursor = self.get('22222222', headers, {'has_access': True})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(cursor.execute.call_args.args[1]['url_path'], 'team')

    def test_header_rut_no_basta_si_el_jwt_es_de_otro(self):
        response, cursor = self.get('22222222', self.auth(Rut='22222222'))
        self.assertEqual(response.status_code, 403)
        cursor.execute.assert_not_called()

    def test_sin_jwt_no_se_omite_el_chequeo(self):
        response, _ = self.get('11111111', {'Rut': '11111111'})
        self.assertEqual(response.status_code, 403)


if __name__ == '__main__':
    unittest.main()
