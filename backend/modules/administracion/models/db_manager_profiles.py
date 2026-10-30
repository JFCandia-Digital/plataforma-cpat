from backend.modules.administracion.utils.logger import logger_decorator
from backend.modules.administracion.models.base_db_manager import BaseDBMaganer
from backend.modules.administracion.utils.responses_factory import ResponseFactory
from backend.modules.administracion.utils.queries import Queries


class DBProfilesManager(BaseDBMaganer):
    def __init__(self):
        self.queries = Queries()

    @logger_decorator
    def get(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo para listar perfiles de la BD
        """
        cursor.execute(self.queries.get_profiles_query(profile_id=kwargs.get("profile_id")))
        profiles = cursor.fetchall()
        if kwargs.get("profile_id") and not profiles:
            return ResponseFactory.profile_not_exists(profile_id=kwargs["profile_id"])
        response = []
        index = modulo_id = -1
        current_id = None
        for profile in profiles:
            if profile["mostrar"]:
                if not response or current_id != profile["id"]:
                    index += 1
                    partial_profile = {
                        key: value
                        for key, value in profile.items()
                        if key in ["id", "nombre", "etiqueta", "descripcion", "vistas"]
                    }
                    partial_profile["permisos"] = []
                    response.append(partial_profile)
                if (
                    "ver" or "agregar" or "editar" or "borrar" or "eliminar" or "validar_enviar" or "descargar"
                ) in profile.keys() and modulo_id != profile["modulo_id"]:
                    modulo_id = profile["modulo_id"]
                    permissions = {
                        key: value
                        for key, value in profile.items()
                        if key
                        in [
                            "modulo_id",
                            "modulo",
                            "ruta",
                            "politicas",
                            "ver",
                            "agregar",
                            "editar",
                            "borrar",
                            "eliminar",
                            "validar_enviar",
                            "descargar",
                        ]
                    }
                    response[index]["permisos"].append(permissions)
                current_id = profile["id"]
        return response[0] if kwargs.get("profile_id") else {"Items": response}, 200

    @logger_decorator
    def put(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo para modificar permisos de los perfiles en la BD
        """
        response = []
        for profile in kwargs["body"]:
            cursor.execute(self.queries.get_profiles_query(profile_id=kwargs.get("profile_id")))
            profile_exists = cursor.fetchone()
            if not profile_exists or not profile_exists["mostrar"]:
                return ResponseFactory.profile_not_exists(profile_id=kwargs["profile_id"])
            cursor.execute(
                self.queries.select_query(
                    table=self.queries.access,
                    where=[
                        self.queries.access.modulo_id == profile["modulo_id"],
                        self.queries.access.perfil_id == kwargs["profile_id"],
                    ],
                )
            )
            if not cursor.fetchone():
                return ResponseFactory.module_not_exists(modulo_id=profile["modulo_id"])
            cursor.execute(
                self.queries.update_query(
                    table=self.queries.access,
                    values=[
                        (self.queries.access.ver, profile["ver"]),
                        (self.queries.access.agregar, profile["agregar"]),
                        (self.queries.access.editar, profile["editar"]),
                        (self.queries.access.borrar, profile["borrar"]),
                        (self.queries.access.eliminar, profile["eliminar"]),
                        (self.queries.access.validar_enviar, profile["validar_enviar"]),
                        (self.queries.access.descargar, profile["descargar"]),
                    ],
                    where=[
                        self.queries.access.perfil_id == kwargs["profile_id"],
                        self.queries.access.modulo_id == profile["modulo_id"],
                    ],
                )
            )
            cursor.execute(
                self.queries.get_profiles_query(profile_id=kwargs.get("profile_id"), module_id=profile["modulo_id"])
            )
            response.append(cursor.fetchone())
        return response, 200
