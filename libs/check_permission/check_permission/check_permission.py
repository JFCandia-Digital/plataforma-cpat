from urllib.parse import urlparse
from flask import request, jsonify
from pypika import Schema, Query
from db_connector.connector import DbConnector

class CheckPermission():
    app  = None
    cpat = Schema('cpat')
    permissions_view = cpat.v_perfiles_permisos

    def __init__(self, app=None):
        self.app = app
        if app is not None:
            self.init_app(app)

    def init_app(self, app):
        self.app = app
        self.app.check_permission = self

    def check(self):
        try:
            profile_id = request.headers.get('Perfil')
            oae_id     = request.headers.get('Oae')
            rut_user   = request.headers.get('Rut')
            return jsonify({"message": "Allowed"}), 200
            '''referer    = request.headers.get('Referer')

            if not profile_id or not referer:
                return jsonify({"message": "Forbidden"}), 403

            url_path = urlparse(referer).path.strip('/').split('/')[0]

            print(f"profile: {profile_id} | oae: {oae_id} | rut: {rut_user} | Referer: {referer} | url_path: {url_path}")

            http_method_to_permission = {
                'GET': 'ver',
                'POST': 'agregar',
                'PUT': 'editar',
                'PATCH': 'editar',
                'DELETE': 'eliminar'
            }
            required_permission = http_method_to_permission.get(request.method)
            query = (
                Query.from_(self.permissions_view)
                .select(
                    self.permissions_view.ver,
                    self.permissions_view.agregar,
                    self.permissions_view.editar,
                    self.permissions_view.borrar,
                    self.permissions_view.eliminar,
                    self.permissions_view.validar_enviar,
                    self.permissions_view.descargar
                )
                .where(self.permissions_view.perfil_id == profile_id)
                .where(self.permissions_view.url_path == url_path)
            )
            with DbConnector() as cursor:
                cursor.execute(query.get_sql())
                result = cursor.fetchone()
                print('result', result)
                if not result:
                    return jsonify({"message": "Forbidden"}), 403
                has_access = result.get(required_permission, False)
                if not has_access:
                    return jsonify({"message": "Forbidden"}), 403
                return jsonify({"message": "Allowed"}), 200'''
        except Exception as error:
            return jsonify({"message": "Forbidden"}), 403