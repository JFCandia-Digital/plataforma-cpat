import copy
from datetime import datetime
import logging
import psycopg2.errors

from backend.modules.administracion.utils.logger import logger_decorator
from backend.modules.administracion.models.base_db_manager import BaseDBMaganer
from backend.modules.administracion.utils.responses_factory import ResponseFactory
from backend.modules.administracion.utils.queries import Queries
from backend.modules.administracion.validations.validate_users import validar_edicion_usuario


logger = logging.getLogger(__name__)


class DBUsersManager(BaseDBMaganer):
    def __init__(self):
        self.queries = Queries()

    @logger_decorator
    def get(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo para obtener el listado de usuarios en la BD
        """
        logging.info("db_manager_users /usuarios/<user_id>")

        status_code = 200
        query = self.queries.get_user_permissions_query(rut=kwargs.get("rut"), params=kwargs["params"])
        cursor.execute(query)
        result = cursor.fetchall()
        if kwargs.get("rut") and not result:
            return ResponseFactory.user_not_exists(rut=kwargs.get("rut"))

        logging.info("usuarios filas=%s", len(result) if result else 0)
        logging.info("status_code %s", status_code)

        return result, status_code

    @logger_decorator
    def post(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo para crear un usuarios en la BD
        """
        response, status_code = self._post_validations(
            cursor=cursor,
            rut=kwargs["body"]["rut"],
            oae_id=kwargs["oae_id"],
            profile_id=kwargs["profile_id"],
            rut_creator=kwargs["headers"]["rut"],
            oae_creator=kwargs["headers"]["oae"],
        )
        if status_code == 200:
            try:
                cursor.execute(
                    self.queries.insert_query(
                        table=self.queries.users,
                        columns=tuple(kwargs["body"].keys()),
                        values=tuple(kwargs["body"].values()),
                    )
                )
            except psycopg2.errors.UniqueViolation:
                # El usuario ya existe. GET /usuarios/<rut> no entrega su correo fuera de su institución,
                # así que quien lo suma ingresa uno y queda como su correo.
                cursor.execute(
                    self.queries.update_query(
                        table=self.queries.users,
                        values=[
                            (self.queries.users.estado, True),
                            (self.queries.users.correo, kwargs["body"]["correo"]),
                            (self.queries.users.fecha_actualizacion, kwargs["body"]["fecha_actualizacion"]),
                        ],
                        where=[self.queries.users.rut == kwargs["body"]["rut"]],
                    )
                )
            self.user_data = self.get_user_data(cursor=cursor, queries=self.queries, rut=kwargs["body"]["rut"])
            self.user_data["perfil_name"] = self.get_profile_name(
                cursor=cursor, queries=self.queries, profile_id=kwargs["profile_id"]
            )
            cursor.execute(
                self.queries.insert_query(
                    table=self.queries.users_inst_prof,
                    columns=("rut", "oae_id", "perfil_id", "primer_ingreso"),
                    values=(
                        kwargs["body"]["rut"],
                        kwargs["oae_id"],
                        kwargs["profile_id"],
                        True if kwargs["profile_id"] == 2 else False,
                    ),
                )
            )
            cursor.execute(self.queries.get_user_permissions_query(rut=kwargs["body"]["rut"], params=kwargs["body"]))
            response = cursor.fetchone()
            if kwargs["profile_id"] != 1:
                try:
                    cursor.execute(
                        self.queries.insert_query(
                            table=self.queries.groups,
                            columns=("oae_id", "rut"),
                            values=(kwargs["oae_id"], kwargs["body"]["rut"]),
                            returning=True,
                        )
                    )
                except psycopg2.errors.UniqueViolation:
                    logging.info(f"Ya existe el usuario con rut {kwargs['body']['rut']} en el grupo.")
        return response, status_code

    @logger_decorator
    def put(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo para modificar un usuarios en la BD
        """
        response, status_code = self._user_exists(cursor=cursor, rut=kwargs["rut"])
        if status_code != 200:
            return response, status_code
        cursor.execute(
            self.queries.select_query(
                table=self.queries.users_inst_prof, where=[self.queries.users_inst_prof.rut == kwargs["rut"]]
            )
        )
        headers = kwargs["headers"]
        rechazo = validar_edicion_usuario(
            asignaciones=cursor.fetchall(),
            rut_objetivo=kwargs["rut"],
            rut_solicitante=headers["rut"],
            perfil_header=headers.get("perfil"),
            oae_header=headers.get("oae"),
            estado=kwargs["body"]["estado"],
        )
        if rechazo:
            return rechazo
        cursor.execute(
            self.queries.update_query(
                table=self.queries.users,
                values=[
                    (self.queries.users.nombres, kwargs["body"]["nombres"].title()),
                    (self.queries.users.apellidos, kwargs["body"]["apellidos"].title()),
                    (self.queries.users.correo, kwargs["body"]["correo"]),
                    (self.queries.users.fecha_actualizacion, kwargs["body"]["fecha_actualizacion"]),
                    (self.queries.users.estado, kwargs["body"]["estado"]),
                ],
                where=[self.queries.users.rut == kwargs["rut"]],
                returning=True,
            )
        )
        return cursor.fetchone(), 200

    def _user_exists(self, cursor: object, rut: int, oae_id: int = None, profile_id: int = None) -> tuple:
        cursor.execute(self.queries.select_query(table=self.queries.users, where=[self.queries.users.rut == rut]))
        if not cursor.fetchone():
            return ResponseFactory.user_not_exists(rut=rut)
        if oae_id and profile_id:
            cursor.execute(
                self.queries.select_query(
                    table=self.queries.users_inst_prof,
                    where=[
                        self.queries.users_inst_prof.rut == rut,
                        self.queries.users_inst_prof.oae_id == oae_id,
                        self.queries.users_inst_prof.perfil_id == profile_id,
                    ],
                )
            )
            if not cursor.fetchone():
                return ResponseFactory.not_found(
                    key="rut",
                    message=f"No existe el usuario con rut {rut} para la oae {oae_id} con perfil {profile_id}",
                )
        return {}, 200

    @logger_decorator
    def patch(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo para crear un usuarios en la BD
        """
        response, status_code = self._user_exists(
            cursor=cursor, rut=kwargs["rut"], oae_id=kwargs["body"]["oae_id"], profile_id=kwargs["body"]["perfil_id"]
        )

        if status_code != 200:
            return response, status_code

        cursor.execute(
            self.queries.select_query(
                table=self.queries.profiles, where=[self.queries.profiles.id == kwargs["body"]["a_perfil_id"]]
            )
        )

        profile = cursor.fetchone()
        if not profile:
            return ResponseFactory.profile_not_exists(profile_id=kwargs["body"]["a_perfil_id"])

        response, status_code = self._check_profile_restrictions(
            cursor=cursor, oae=kwargs["body"]["oae_id"], profile=profile
        )

        if status_code == 200:
            cursor.execute(
                self.queries.update_query(
                    table=self.queries.users_inst_prof,
                    values=[
                        (self.queries.users_inst_prof.rut, kwargs["rut"]),
                        (self.queries.users_inst_prof.oae_id, kwargs["body"]["oae_id"]),
                        (self.queries.users_inst_prof.perfil_id, kwargs["body"]["a_perfil_id"]),
                        (
                            self.queries.users_inst_prof.primer_ingreso,
                            True if kwargs["body"]["a_perfil_id"] == 2 else False,
                        ),
                    ],
                    where=[
                        (self.queries.users_inst_prof.rut == kwargs["rut"]),
                        (self.queries.users_inst_prof.oae_id == kwargs["body"]["oae_id"]),
                        (self.queries.users_inst_prof.perfil_id == kwargs["body"]["perfil_id"]),
                    ],
                )
            )
            cursor.execute(
                self.queries.update_query(
                    table=self.queries.users,
                    values=[(self.queries.users.fecha_actualizacion, kwargs["body"]["fecha_actualizacion"])],
                    where=[self.queries.users.rut == kwargs["rut"]],
                    returning=True,
                )
            )
            response = cursor.fetchone()
        return response, status_code

    @logger_decorator
    def delete(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo para eliminar un usuarios en la BD
        """
        response, status_code = self._check_permissions_exists(
            cursor=cursor, rut=kwargs["rut"], oae_id=kwargs["oae_id"], profile_id=kwargs["profile_id"]
        )
        if status_code == 200:
            cursor.execute(
                self.queries.select_query(
                    table=self.queries.users_inst_prof,
                    where=[
                        self.queries.users_inst_prof.rut == kwargs["rut"],
                        self.queries.users_inst_prof.oae_id == kwargs["oae_id"],
                    ],
                )
            )

            query_count = cursor.fetchall()

            if len(query_count) == 1:
                cursor.execute(
                    self.queries.delete_query(
                        table=self.queries.groups,
                        where=[
                            self.queries.groups.rut == kwargs["rut"],
                            self.queries.groups.oae_id == kwargs["oae_id"],
                        ],
                    )
                )

            cursor.execute(
                self.queries.delete_query(
                    table=self.queries.users_inst_prof,
                    where=[
                        self.queries.users_inst_prof.rut == kwargs["rut"],
                        self.queries.users_inst_prof.oae_id == kwargs["oae_id"],
                        self.queries.users_inst_prof.perfil_id == kwargs["profile_id"],
                    ],
                )
            )

            self.user_data = self.get_user_data(cursor=cursor, queries=self.queries, rut=kwargs["rut"])
            response = self._check_user_still_exists(cursor=cursor, rut=kwargs["rut"])
        return response, status_code

    @logger_decorator
    def _check_user_still_exists(self, cursor: object, rut: int):
        cursor.execute(
            self.queries.select_query(
                table=self.queries.users_inst_prof, where=[self.queries.users_inst_prof.rut == rut]
            )
        )
        if not cursor.fetchone():
            cursor.execute(
                self.queries.update_query(
                    table=self.queries.users,
                    values=[(self.queries.users.estado, False)],
                    where=[self.queries.users.rut == rut],
                    returning=True,
                )
            )
            response = cursor.fetchone()
        else:
            response = []
        return response

    @logger_decorator
    def _check_profile_exists(self, cursor: object, profile_id: int) -> tuple:
        cursor.execute(
            self.queries.select_query(table=self.queries.profiles, where=[self.queries.profiles.id == profile_id])
        )
        return cursor.fetchone()

    @logger_decorator
    def _check_permissions_exists(self, cursor: object, rut: int, oae_id: int, profile_id: int) -> tuple:
        cursor.execute(
            self.queries.select_query(
                table=self.queries.users_inst_prof,
                where=[
                    self.queries.users_inst_prof.rut == rut,
                    self.queries.users_inst_prof.oae_id == oae_id,
                    self.queries.users_inst_prof.perfil_id == profile_id,
                ],
            )
        )
        if not cursor.fetchall():
            return ResponseFactory.user_not_exists(rut=rut, oae_id=oae_id, profile_id=profile_id)
        return {}, 200

    @logger_decorator
    def _post_validations(
        self, cursor: object, rut: int, oae_id: int, profile_id: int, rut_creator: int, oae_creator: int
    ) -> tuple:
        response, status_code = self._profile_oae_exists(cursor=cursor, oae=oae_id, profile=profile_id)
        if status_code != 200:
            return response, status_code
        profile = copy.deepcopy(response)
        response, status_code = self._check_profile_restrictions(cursor=cursor, oae=oae_id, profile=response)
        if status_code != 200:
            return response, status_code
        # Perfil del creador en su oae (header, validado por el hook de app.py contra sus asignaciones)
        cursor.execute(self.queries.get_rut_profile(rut=rut_creator, oae=oae_creator))
        creator_profile = cursor.fetchone()
        message = ""
        if not creator_profile:
            message = "Los datos enviados del usuario creador no pertenecen a la plataforma."
        elif creator_profile["descripcion"] == "CTD" and int(oae_id) != int(oae_creator):
            # Solo el Admin tiene alcance sobre otras instituciones
            return ResponseFactory.forbidden(key="oae_id", message="Solo puedes crear usuarios en tu institución.")
        elif creator_profile["descripcion"] == "CTD" and profile["descripcion"] not in ["AI", "E", "II"]:
            message = 'El perfil del usuario creador no esta habilitado para crear un usuario con un perfil diferente a "Autoridad Institucional", "Editor" o "Invitado Institucional".'
        elif creator_profile["descripcion"] not in ["Admin", "CTD"]:
            message = "El perfil del usuario creador no esta habilitado para crear usuarios."
        else:
            return {}, 200
        return ResponseFactory.not_allowed(key="perfil", message=message)

    @logger_decorator
    def _profile_oae_exists(self, cursor, oae, profile):
        cursor.execute(self.queries.select_query(table=self.queries.oaes, where=[self.queries.oaes.id == oae]))
        if not cursor.fetchone():
            return ResponseFactory.not_found(key="oae_id", message=f"No existe la institucion con el id {oae}.")
        profile = self._check_profile_exists(cursor, profile_id=profile)
        if not profile:
            return ResponseFactory.profile_not_exists(profile_id=profile)
        return profile, 200

    @logger_decorator
    def _check_profile_restrictions(self, cursor: object, oae: int, profile: dict = None) -> tuple:
        if profile.get("restricciones") == 1:
            cursor.execute(
                self.queries.select_query(
                    table=self.queries.users_inst_prof,
                    where=[
                        self.queries.users_inst_prof.oae_id == oae,
                        self.queries.users_inst_prof.perfil_id == profile["id"],
                    ],
                )
            )
            if cursor.fetchone():
                return ResponseFactory.profile_limitation(oae_id=oae, profile_id=profile["id"])
        return {}, 200

    @logger_decorator
    def get_users_institutions(self, body) -> tuple:
        """
        Metodo para obtener uno o todos los usuarios de la base de datos
        """
        from backend.shared.db_connector.connector import DbConnector

        with DbConnector() as cursor:
            cursor.execute(self.queries.get_users_institutions(body=body))
            users_institutions = cursor.fetchall()
        return {"Items": users_institutions}, 200
