from datetime import datetime
import logging
import psycopg2.errors
import psycopg2.extras
from pypika import Order

from backend.modules.administracion.excel_manager.excel_manager_pa import ExcelManagerPA
from backend.modules.administracion.models.base_db_manager import BaseDBMaganer
from backend.modules.administracion.utils.logger import logger_decorator
from backend.modules.administracion.utils.queries import Queries
from backend.modules.administracion.utils.responses_factory import ResponseFactory


class DBBulkLoad(BaseDBMaganer):
    def __init__(self):
        self.queries = Queries()

    @logger_decorator
    def _save_data_in_table(self, cursor: object, rut: int, file_name: str, module: str, date: str) -> None:
        cursor.execute(self.queries.select_query(table=self.queries.users, where=[self.queries.users.rut == rut]))
        user = cursor.fetchone()
        cursor.execute(
            self.queries.insert_query(
                table=self.queries.bulk_load,
                columns=["archivo", "usuario", "modulo", "fecha"],
                values=[file_name, f"{user['nombres']} {user['apellidos']}", module, date],
            )
        )

    def get_creation_date(self):
        return datetime.now(self.time_zone)


class DBBulkLoadUsers(DBBulkLoad):
    @logger_decorator
    def get(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo para obtener el listado de cargas masivas
        """
        cursor.execute(self.queries.select_query(table=self.queries.bulk_load, order_by={"fecha": Order.desc}))
        return cursor.fetchall(), 200

    @logger_decorator
    def post(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo para cargar los datos de carga masiva en la base de datos
        """
        response, status_code = self._check_resources(cursor=cursor, df=kwargs["df"])
        if status_code != 200:
            return response, status_code

        creation_date = self.get_creation_date()

        kwargs["df"]["fecha_creacion"] = kwargs["df"]["fecha_actualizacion"] = creation_date
        kwargs["df"]["estado"] = True

        users_data = kwargs["df"][
            [
                "rut",
                "digito_verificador",
                "nombres",
                "apellidos",
                "correo",
                "fecha_creacion",
                "fecha_actualizacion",
                "estado",
            ]
        ]
        users_data = users_data.drop_duplicates(subset="rut")
        try:
            psycopg2.extras.execute_values(
                cursor,
                """
                insert into cpat.usuarios("rut", "digito_verificador", "nombres", "apellidos", "correo", "fecha_creacion", "fecha_actualizacion", "estado")
                    values %s
                    on conflict ("rut") do update set
                    "digito_verificador"=excluded."digito_verificador", "nombres"=excluded."nombres", "apellidos"=excluded."apellidos",
                    "correo"=excluded."correo", "fecha_actualizacion"=excluded."fecha_actualizacion", "estado"=excluded."estado";
                """,
                users_data.itertuples(index=False, name=None),
                page_size=1000,
            )
        except psycopg2.errors.CardinalityViolation:
            logging.info("Existen valores duplicados en el excel.")
        else:
            self._save_users_profiles_and_groups(cursor, kwargs["df"])
            self._save_data_in_table(
                cursor=cursor,
                rut=kwargs["rut"],
                file_name=kwargs["body"]["archivo"],
                module="usuarios",
                date=creation_date,
            )
        return {"mensaje": ["Se cargo toda la informacion exitosamente."]}, 200

    def _check_resources(self, cursor, df):
        response, status_code = self._check_oaes_exist(cursor, df)
        if status_code != 200:
            return response, status_code
        response, status_code = self._check_profile_exist(cursor, df)
        return response, status_code

    def _check_oaes_exist(self, cursor, df):
        cursor.execute(self.queries.select_query(table=self.queries.oaes))
        oaes = cursor.fetchall()
        existing_oaes = [value["codigo"] for value in oaes]
        non_existing_oaes = ~df["codigo_oae"].isin(existing_oaes)
        if non_existing_oaes.any():
            return {
                "oaes_no_existentes": [oae for oae in df[non_existing_oaes]["codigo_oae"]],
                "oaes_posibles": existing_oaes,
            }, 400
        oaes_id = {oae["codigo"]: oae["id"] for oae in oaes}
        df["oae"] = df["codigo_oae"].map(oaes_id)
        return {}, 200

    def _check_profile_exist(self, cursor, df):
        cursor.execute(self.queries.select_query(table=self.queries.profiles))
        profiles = cursor.fetchall()
        existing_profiles = [value["etiqueta"] for value in profiles]
        non_existing_profiles = ~df["perfil"].isin(existing_profiles)
        if non_existing_profiles.any():
            return {
                "perfiles_no_existentes": [perfil for perfil in df[non_existing_profiles]["perfil"]],
                "perfiles_posibles": existing_profiles,
            }, 400
        profiles_id = {profile["etiqueta"]: profile["id"] for profile in profiles}
        df["perfil_id"] = df["perfil"].map(profiles_id)
        return {}, 200

    def _save_users_profiles_and_groups(self, cursor, df):
        users_inst_prof_data = df[["rut", "oae", "perfil_id"]]
        users_inst_prof_data = users_inst_prof_data.drop_duplicates()
        for row in users_inst_prof_data.itertuples(index=False, name=None):
            cursor.execute(
                self.queries.delete_query(
                    table=self.queries.users_inst_prof,
                    where=[self.queries.users_inst_prof.rut == row[0], self.queries.users_inst_prof.oae_id == row[1]],
                )
            )
            cursor.execute(
                self.queries.insert_query(
                    table=self.queries.users_inst_prof, columns=("rut", "oae_id", "perfil_id"), values=row
                )
            )
            try:
                if row[2] != 1:
                    cursor.execute(
                        self.queries.insert_query(
                            table=self.queries.groups, columns=("oae_id", "rut"), values=(row[1], row[0])
                        )
                    )
            except psycopg2.errors.UniqueViolation:
                logging.info(f"El usuario {row[1]} ya existe en la tabla para la oae {row[0]}.")


class DBBulkLoadPA(DBBulkLoad):
    @logger_decorator
    def post(self, cursor: object, **kwargs) -> tuple:
        procedures_names = self._get_procedure_names(cursor=cursor, oae=kwargs["body"]["oae_id"])
        db_questions, question_types = self._get_db_questions(cursor=cursor)
        excel_manager = ExcelManagerPA(prefix="cargas/caracterizacion", file_name=kwargs["body"]["archivo"])
        response, status_code = excel_manager.excel_processor(
            question_types=question_types, procedures_names=procedures_names
        )
        if status_code != 200:
            return response, status_code
        creation_date = self.get_creation_date()
        ids_procedimientos = self._load_pa(
            cursor=cursor, df=excel_manager.df, oae=kwargs["body"]["oae_id"], creation_date=creation_date
        )
        self._load_answers(
            cursor=cursor,
            df=excel_manager.df,
            ids_procedimientos=ids_procedimientos,
            db_questions=db_questions,
            rut=kwargs["headers"]["rut"],
            creation_date=creation_date,
        )
        self._save_data_in_table(
            cursor=cursor,
            rut=kwargs["headers"]["rut"],
            file_name=kwargs["body"]["archivo"],
            module="caracterizacion",
            date=creation_date,
        )
        return {"mensaje": ["Se cargo toda la informacion exitosamente."]}, 200

    def _get_procedure_names(self, cursor, oae) -> list:
        cursor.execute(
            self.queries.select_query(
                table=self.queries.admin_procedures,
                select="nombre_proceso_administrativo",
                where=[(self.queries.admin_procedures.id_institucion == oae)],
            )
        )
        return [procedure_name["nombre_proceso_administrativo"] for procedure_name in cursor.fetchall()]

    def _get_db_questions(self, cursor) -> tuple:
        cursor.execute("""
            select p.secuencia, p.etiqueta_pregunta, p.pregunta, p.id_pregunta, p.tipo_respuesta_render, a.labels , a.id_alternativa
            from cpat.preguntas p left join cpat.alternativas a on p.id_pregunta = a.id_pregunta
            where p.carga_masiva = true
            order by secuencia asc;
        """)
        db_questions = cursor.fetchall()
        question_types = {}
        [question_types.setdefault(question["pregunta"], []).append(question["labels"]) for question in db_questions]
        question_types["Tipo de registro"] = ["TR", "PA", "PT"]
        return db_questions, question_types

    def _load_pa(self, cursor, df, oae, creation_date):
        df_pa = df[["Nombre", "Tipo de registro"]]
        df.drop(columns=["Tipo de registro"], inplace=True)
        df_pa.rename(
            columns={"Nombre": "nombre_proceso_administrativo", "Tipo de registro": "tipo_procedimiento"}, inplace=True
        )
        df_pa.loc[:, "id_institucion"] = oae
        df_pa.loc[:, "activo"] = True
        df_pa.loc[:, "estado"] = "Pendiente"
        df_pa.loc[:, ("fecha_creacion", "fecha_actualizacion")] = creation_date
        ids_procedimientos = psycopg2.extras.execute_values(
            cursor,
            """
            insert into cpat.procedimiento_administrativo("nombre_proceso_administrativo", "tipo_procedimiento", "id_institucion", "activo", "estado", "fecha_creacion", "fecha_actualizacion")
                values %s returning id ;
        """,
            df_pa.itertuples(index=False, name=None),
            page_size=1000,
            fetch=True,
        )
        return ids_procedimientos

    def _load_answers(self, cursor, df, ids_procedimientos, db_questions, rut, creation_date):
        answers_df = []
        index_id_procedimiento = 0
        for row in df.itertuples(index=False):
            i = 0
            for answer in row:
                try:
                    id_pregunta, id_alternativa = [
                        (question["id_pregunta"], question["id_alternativa"])
                        for question in db_questions
                        if question["pregunta"] == df.columns[i] and question["labels"] in [answer, None]
                    ][0]
                    metadata = '{"id_alternativas_escogidas": %s, "texto_libre": "%s"}' % (
                        [id_alternativa] if id_alternativa else [],
                        answer,
                    )
                    answers_df.append(
                        (
                            id_pregunta,
                            id_alternativa,
                            metadata,
                            rut,
                            str(creation_date),
                            str(creation_date),
                            ids_procedimientos[index_id_procedimiento]["id"],
                            1,
                        )
                    )
                except IndexError:
                    pass
                i += 1
            index_id_procedimiento += 1
        psycopg2.extras.execute_values(
            cursor,
            """
            insert into cpat.respuestas("id_pregunta", "id_alternativa", "metadata", "rut_creador", "fecha_creacion", "fecha_actualizacion", "id_procedimiento", "indice")
                values %s
        """,
            answers_df,
            page_size=1000,
        )
