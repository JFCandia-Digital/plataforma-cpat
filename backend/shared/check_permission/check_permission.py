import logging
from urllib.parse import urlparse
from flask import request
from psycopg2 import sql
from werkzeug.exceptions import Forbidden
from backend.shared.check_permission.decorators import _jwt_identity
from backend.shared.constantes import PermissionEnum
from backend.shared.db_connector.connector import DbConnector

logger = logging.getLogger(__name__)


class CheckPermission:
    """
    Valida que el usuario (rut, ya verificado contra el JWT en app.py) tenga el
    perfil indicado en la institución indicada, y que ese perfil tenga el
    permiso pedido en el módulo del front desde el que se hace la llamada.
    """

    app = None

    # Membresía usuario/oae/perfil + permiso del módulo en una sola consulta.
    # El nombre de la columna sale de PermissionEnum; nunca del request.
    PERMISSION_QUERY = sql.SQL("""
        SELECT pp.{column} AS has_access
        FROM cpat.usuarios u
        JOIN cpat.usuarios_instituciones_perfiles uip ON uip.rut = u.rut
        JOIN cpat.v_perfiles_permisos pp ON pp.perfil_id = uip.perfil_id
        WHERE u.rut = %(rut)s
          AND uip.oae_id = %(oae_id)s
          AND uip.perfil_id = %(perfil_id)s
          AND pp.url_path = %(url_path)s
        LIMIT 1
    """)

    def __init__(self, app=None):
        self.app = app
        if app is not None:
            self.init_app(app)

    def init_app(self, app):
        self.app = app
        self.app.check_permission = self

    @staticmethod
    def module_from_path(current_path):
        """'/management/contents?x=1#y' -> 'management'."""
        if not current_path:
            return None
        path = urlparse(current_path).path
        return path.strip("/").split("/")[0] or None

    def check(self, permission, modules, default_module=None, fallback_module=None):
        """
        Lanza Forbidden si el acceso no está permitido. Los errores de BD se
        propagan (500) en vez de disfrazarse de 403.

        modules: módulos del front (cpat.modulos.url_path) desde los que se
            puede llamar al endpoint. Un Current-path fuera de esta lista se
            rechaza.
        default_module: módulo a usar si el cliente no envía Current-path.
            Sin él, el header es obligatorio.
        fallback_module: módulo contra el que se valida cuando el Current-path
            no está en `modules` (p. ej. /settings), en vez de rechazar.
        """
        permission = PermissionEnum(permission)
        endpoint = f"{request.method} {request.path}"

        profile_id = request.headers.get("Perfil")
        oae_id = request.headers.get("Oae")
        user_rut = request.headers.get("Rut")
        current_path = request.headers.get("Current-path")
        # Los headers vienen del cliente y no van al log sin validar (inyección en logs).
        # El rut del log sale del JWT: exigir_jwt (app.py) ya exige que el header Rut coincida.
        rut_log = _jwt_identity()
        # logger.info(
        #     f"check_permission {endpoint}: permiso={permission.value} modulos={sorted(modules)} "
        #     f"default={default_module} rut={rut_log}"
        # )

        if not all([profile_id, oae_id, user_rut]):
            logger.warning(f"check_permission {endpoint}: denegado, faltan headers Perfil/Oae/Rut")
            raise Forbidden("Faltan headers")
        if not all(valor.isascii() and valor.isdigit() for valor in (profile_id, oae_id)):
            logger.warning(f"check_permission {endpoint}: denegado, Perfil/Oae no numéricos")
            raise Forbidden("Headers inválidos")
        profile_id, oae_id = int(profile_id), int(oae_id)

        path_module = self.module_from_path(current_path)
        module = path_module or default_module
        if not module:
            logger.warning(f"check_permission {endpoint}: denegado, falta Current-path y no hay default_module")
            raise Forbidden("Falta header Current-path")
        if module not in modules:
            if not fallback_module:
                logger.warning(f"check_permission {endpoint}: denegado, módulo '{module}' no está en {sorted(modules)}")
                raise Forbidden("Unauthorized")
            logger.info(
                f"check_permission {endpoint}: módulo '{module}' no permitido, se valida con '{fallback_module}'"
            )
            module = fallback_module
        logger.debug(
            f"check_permission {endpoint}: módulo '{module}' "
            f"(desde {'Current-path' if path_module else 'default_module'})"
        )

        query = self.PERMISSION_QUERY.format(column=sql.Identifier(permission.value))
        params = {
            "rut": user_rut.strip(),
            "oae_id": oae_id,
            "perfil_id": profile_id,
            "url_path": module,
        }
        try:
            with DbConnector() as cursor:
                cursor.execute(query, params)
                record = cursor.fetchone()
        except Exception:
            logger.exception(
                f"check_permission {endpoint}: error consultando permisos "
                f"(rut={rut_log} perfil={profile_id} oae={oae_id} módulo='{module}')"
            )
            raise

        if not record:
            # logger.warning(
            #     f"check_permission {endpoint}: denegado, rut={rut_log} sin perfil {profile_id} "
            #     f"en oae {oae_id} o sin acceso configurado al módulo '{module}'"
            # )
            raise Forbidden("Unauthorized")
        if not record.get("has_access"):
            # logger.warning(
            #     f"check_permission {endpoint}: denegado, perfil {profile_id} tiene "
            #     f"{permission.value}={record.get('has_access')} en '{module}'"
            # )
            raise Forbidden("Unauthorized")

        logger.info(f"check_permission {endpoint}: permitido ({permission.value} en '{module}', perfil {profile_id})")
