import logging
import psycopg2.errors
from pypika import Schema, Table, Query, Order, functions as fn
import pytz
from backend.modules.administracion.models.base_db_manager import BaseDBMaganer
from backend.modules.administracion.utils.logger import logger_decorator


cpat = Schema("cpat")
usuarios = Table("usuarios", schema=cpat)
instituciones = Table("instituciones", schema=cpat)
user_i_perfil = Table("usuarios_instituciones_perfiles", schema=cpat)


class DBEmailsManager(BaseDBMaganer):
    def __init__(self):
        self.dateformat = "%Y-%m-%dT%H:%M"
        self.dateformat_specific = "%Y-%m-%d %H:%M:%S"
        self.tzone = "Chile/Continental"

    @logger_decorator
    def get(self, cursor: object, **kwargs) -> tuple:
        nivel_notificacion = kwargs.get("nivel_notificacion", None)

        query = (
            Query.from_(usuarios)
            .join(user_i_perfil)
            .on(usuarios.rut == user_i_perfil.rut)
            .join(instituciones)
            .on(user_i_perfil.oae_id == instituciones.id)
            .select(usuarios.correo)
            .where(user_i_perfil.perfil_id.isin([2, 4]))
            .where(instituciones.vigente == True)
            .where(usuarios.estado == True)
            .where(~usuarios.correo.isnull())
            .groupby(usuarios.correo)
        )

        logging.info(f"nivel_notificacion: {nivel_notificacion}")
        if nivel_notificacion == 0:
            logging.info(f"IF: {nivel_notificacion}")
            query = query.where(~fn.Lower(instituciones.tipo).isin(["mun", "municipalidad"]))
        elif nivel_notificacion == 1:
            logging.info(f"ELSE: {nivel_notificacion}")
            query = query.where(fn.Lower(instituciones.tipo).isin(["mun", "municipalidad"]))

        sql_query = query.get_sql()

        logging.info(f"SQL: {sql_query}")

        cursor.execute(sql_query)
        response = cursor.fetchall()
        if response == []:
            return [], 404

        return response, 200
