import psycopg2.errors

from backend.modules.administracion.utils.logger import logger_decorator
from backend.modules.administracion.models.base_db_manager import BaseDBMaganer
from backend.modules.administracion.utils.responses_factory import ResponseFactory
from backend.modules.administracion.utils.queries import Queries

import logging

logger = logging.getLogger(__name__)


class DBGroupsManager(BaseDBMaganer):
    def __init__(self):
        self.queries = Queries()

    @logger_decorator
    def get(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo para obtener el listado de grupos en la BD
        """
        cursor.execute(self.queries.get_users_groups(oae_id=kwargs["headers"]["oae"]))
        groups_data = cursor.fetchall()
        return {"Items": groups_data}, 200

    @logger_decorator
    def delete(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo para eliminar un usuario de un grupo en la BD
        """
        if int(kwargs["perfil_id"]) == 1 and int(kwargs["headers"]["perfil"]) != 1:
            return ResponseFactory.forbidden(
                key="perfil_id", message="Solo un Administrador puede quitar el perfil Administrador."
            )
        cursor.execute(self.queries.get_users_groups(oae_id=kwargs["headers"]["oae"], rut=kwargs["rut"]))
        if not cursor.fetchone():
            return ResponseFactory.not_found(
                key="rut", message=f"No existe el usuario con rut {kwargs['rut']} en este grupo."
            )
        cursor.execute(
            self.queries.select_query(
                table=self.queries.users_inst_prof,
                where=[
                    self.queries.users_inst_prof.rut == kwargs["rut"],
                    self.queries.users_inst_prof.oae_id == kwargs["headers"]["oae"],
                    self.queries.users_inst_prof.perfil_id == kwargs["perfil_id"],
                ],
            )
        )
        if not cursor.fetchone():
            return ResponseFactory.not_found(
                key="rut",
                message=f"No existe el usuario con rut {kwargs['rut']} para la oae {kwargs['headers']['oae']} con perfil {kwargs['perfil_id']}",
            )

        self._delete_user_from_group(cursor=cursor, rut=kwargs["rut"], oae_id=kwargs["headers"]["oae"])
        cursor.execute(
            self.queries.delete_query(
                table=self.queries.users_inst_prof,
                where=[
                    self.queries.users_inst_prof.rut == kwargs["rut"],
                    self.queries.users_inst_prof.oae_id == kwargs["headers"]["oae"],
                    self.queries.users_inst_prof.perfil_id == kwargs["perfil_id"],
                ],
            )
        )
        self.user_data = self.get_user_data(cursor=cursor, queries=self.queries, rut=kwargs["rut"])
        self._check_user_still_exists(cursor=cursor, rut=kwargs["rut"])
        cursor.execute(
            self.queries.select_query(
                table=self.queries.groups, where=[self.queries.groups.oae_id == kwargs["headers"]["oae"]]
            )
        )
        groups_data = cursor.fetchall()
        if len(groups_data) == 1:
            cursor.execute(
                self.queries.update_query(
                    table=self.queries.users_inst_prof,
                    values=[(self.queries.users_inst_prof.primer_ingreso, True)],
                    where=[
                        self.queries.users_inst_prof.rut == groups_data[0]["rut"],
                        self.queries.users_inst_prof.oae_id == groups_data[0]["oae_id"],
                        self.queries.users_inst_prof.perfil_id == 2,
                    ],
                )
            )
        return [], 204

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
    def _delete_user_from_group(self, cursor: object, rut: int, oae_id: int):
        cursor.execute(
            self.queries.select_query(
                table=self.queries.users_inst_prof,
                where=[self.queries.users_inst_prof.rut == rut, self.queries.users_inst_prof.oae_id == oae_id],
            )
        )

        query_count = cursor.fetchall()

        if len(query_count) == 1:
            cursor.execute(
                self.queries.delete_query(
                    table=self.queries.groups,
                    where=[self.queries.groups.oae_id == oae_id, self.queries.groups.rut == rut],
                )
            )

    @logger_decorator
    def patch(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo para agregar un usuario a un grupo en la BD
        """
        cursor.execute(
            self.queries.select_query(table=self.queries.oaes, where=[self.queries.oaes.id == kwargs["headers"]["oae"]])
        )
        if not cursor.fetchone():
            return ResponseFactory.not_found(
                key="oae_id", message=f"No existe la institucion con id {kwargs['headers']['oae']}."
            )
        cursor.execute(
            self.queries.select_query(
                table=self.queries.users_inst_prof,
                where=[
                    self.queries.users_inst_prof.rut == kwargs["body"]["rut"],
                    self.queries.users_inst_prof.oae_id == kwargs["headers"]["oae"],
                ],
            )
        )
        if not cursor.fetchone():
            return ResponseFactory.not_found(
                key="rut",
                message=f"No existe el usuario con rut {kwargs['body']['rut']} en la institucion con id {kwargs['headers']['oae']}.",
            )
        try:
            cursor.execute(
                self.queries.insert_query(
                    table=self.queries.groups,
                    columns=("oae_id", "rut"),
                    values=(kwargs["headers"]["oae"], kwargs["body"]["rut"]),
                    returning=True,
                )
            )
        except psycopg2.errors.UniqueViolation:
            return ResponseFactory.not_allowed(
                key="rut", message=f"Ya existe el usuario con rut {kwargs['body']['rut']} en el grupo."
            )
        return cursor.fetchone(), 200
