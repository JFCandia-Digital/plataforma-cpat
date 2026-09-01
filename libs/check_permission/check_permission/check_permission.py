from urllib.parse import urlparse
from flask import request, jsonify
from pypika import Schema, Query
from db_connector.connector import DbConnector

class CheckPermission:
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

    def check(self, method='ver'):
        try:
            profile_id   = request.headers.get('Perfil')
            oae_id       = request.headers.get('Oae')
            user_rut     = request.headers.get('Rut')
            current_path = request.headers.get('Current-path')

            if not all([profile_id, oae_id, user_rut]):
                return jsonify({"message": "Faltan headers"}), 403 

            if current_path:          
                url_path = current_path.strip('/').split('/')[0]

                users = self.cpat.usuarios
                user_profiles = self.cpat.usuarios_instituciones_perfiles

                step1_query = (
                    Query.from_(users)
                    .join(user_profiles).on(users.rut == user_profiles.rut)
                    .select(users.star)
                    .where(users.rut == user_rut)
                    .where(user_profiles.oae_id == oae_id)
                    .where(user_profiles.perfil_id == profile_id)
                )
                step2_query = (
                    Query.from_(self.permissions_view)
                    .select(self.permissions_view.star)
                    .where(self.permissions_view.url_path == url_path)
                    .where(self.permissions_view.perfil_id == profile_id)
                )
                with DbConnector() as cursor:
                    cursor.execute(step1_query.get_sql())
                    if not cursor.fetchone():
                        return jsonify({"message": "Unauthorized"}), 403

                    cursor.execute(step2_query.get_sql())
                    permission_record = cursor.fetchone()

                    if not permission_record:
                        return jsonify({"message": "No configuration found for this route"}), 403

                    has_access = permission_record.get(method, False)
                    if not has_access:
                        return jsonify({"message": "Unauthorized"}), 403

            return jsonify({"message": "Allowed"}), 200
        except Exception as error:
            return jsonify({"message": "Forbidden"}), 403