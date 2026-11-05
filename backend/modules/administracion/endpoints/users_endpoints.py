from datetime import datetime
import logging
import pytz

from backend.modules.administracion.endpoints.base_endpoints import BaseEndpoints
from backend.modules.administracion.utils.logger import logger_decorator
from backend.modules.administracion.utils.queries import Queries


@logger_decorator
class UsersEndpoints(BaseEndpoints):
    """
    Clase que se encarga del crud de usuarios
    """

    rules = {
        "r": "view_",
        "w": "create_",
        "p": "edit_",
        "d": "delete_",
        "e": "delete_",
        "de": "download_",
        "ve": "view_",
    }

    @logger_decorator
    def get(self, rut: int, params: dict) -> tuple:
        """
        Metodo para obtener uno o todos los usuarios de la base de datos
        """
        db_response, status_code = self._db_conn(method="GET", rut=rut, params=params)
        if rut and status_code == 200:
            return self._build_users(db_data=db_response)
        return db_response if rut else {"Items": db_response}, status_code

    @logger_decorator
    def _build_users(self, db_data):
        response = {"roles": []}
        oae_id = profile_id = None
        index = -1
        for data in db_data:
            if data["perfil_id"] != profile_id:
                profile_id = data["perfil_id"]
                profile = self._build_profile(data)
            else:
                try:
                    [
                        profile["politicas"].add(f"{self.rules[rule]}{view}")
                        for view in data["politicas"].split(",")
                        for rule in ["r", "w", "p", "d", "e", "ve", "de"]
                        if data[rule]
                    ]
                except AttributeError:
                    logging.info(f"El usuario {data['rut']} no tiene perfiles")
            if not response.get("rut"):
                user_data = {
                    key: value
                    for key, value in data.items()
                    if key
                    in [
                        "rut",
                        "digito_verificador",
                        "nombres",
                        "apellidos",
                        "correo",
                        "fecha_creacion",
                        "fecha_actualizacion",
                        "estado",
                    ]
                }
                response.update(user_data)
            if data["oae_id"] != oae_id:
                index += 1
                oae_id = data["oae_id"]
                rol = {
                    "oae_id": data["oae_id"],
                    "oae": data["oae"],
                    "primer_ingreso": data["primer_ingreso"],
                    "perfiles": [profile],
                }
                response["roles"].append(rol)
            elif oae_id and data["oae_id"] == oae_id:
                self._add_profile(
                    profile_id=profile_id,
                    profile=profile,
                    response=response,
                    index=index,
                    primer_ingreso=data["primer_ingreso"],
                )
        return response, 200

    @logger_decorator
    def _build_profile(self, data):
        return {
            "perfil_id": data["perfil_id"],
            "nombre": data["perfil"],
            "perfil_etiqueta": data["perfil_etiqueta"],
            "politicas": {
                f"{self.rules[rule]}{view}"
                for view in data["politicas"].split(",")
                for rule in ["r", "w", "p", "d"]
                if data[rule]
            },
        }

    @logger_decorator
    def _add_profile(self, profile_id: int, profile: dict, response: dict, index: int, primer_ingreso: bool) -> None:
        try:
            if profile_id not in [profile["perfil_id"] for profile in response["roles"][index]["perfiles"]]:
                response["roles"][index]["perfiles"].append(profile)
        except IndexError:
            pass
        if profile_id == 2:
            response["roles"][index]["primer_ingreso"] = primer_ingreso

    @logger_decorator
    def post(self, body: dict, headers: dict) -> tuple:
        """
        Metodo para crear un usuario
        """
        profile_id = body["perfil_id"]
        oae_id = body["oae_id"]
        del body["perfil_id"]
        del body["oae_id"]
        body["fecha_creacion"] = body["fecha_actualizacion"] = self._get_time()
        return self._db_conn(method="POST", body=body, oae_id=oae_id, profile_id=profile_id, headers=headers)

    @logger_decorator
    def put(self, rut: int, body: dict, headers: dict) -> tuple:
        """
        Metodo para modificar un usuario
        """
        body["fecha_actualizacion"] = self._get_time()
        return self._db_conn(method="PUT", rut=rut, body=body, headers=headers)

    @logger_decorator
    def patch(self, rut: int, body: dict, headers: dict) -> tuple:
        """
        Metodo para modificar un usuario
        """
        body["fecha_actualizacion"] = self._get_time()
        return self._db_conn(method="PATCH", rut=rut, body=body, headers=headers)

    @logger_decorator
    def _get_time(self):
        return datetime.now(pytz.timezone("Chile/Continental")).strftime("%Y-%m-%d %H:%M:%S")
