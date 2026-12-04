from datetime import datetime
import pytz
import logging
import psycopg2.errors
from psycopg2 import extras
from pypika import Query, Schema, Case, JoinType, Order
from pypika import PostgreSQLQuery as Query
from pypika import functions as fn
import pandas as pd
import openpyxl
from openpyxl.styles import Alignment
from openpyxl.utils import get_column_letter
import json
import os
import uuid
import io
from backend.shared.db_connector.connector import DbConnector
from backend.modules.transaccion.functions import generals
from backend.modules.transaccion.functions import s3_actions
from sqlalchemy import create_engine
from tabulate import tabulate

logger = logging.getLogger(__name__)


class TransactionException(Exception):
    pass


class OAENotFoundException(Exception):
    pass


def generate_excel_file_with_data(file, df, msg):
    try:
        with pd.ExcelWriter(file, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, startrow=1)
            worksheet = writer.sheets["Sheet1"]

            # F29 (CWE-1236): Forzar tipo texto en celdas de texto/fórmulas para neutralizar formula injection
            formula_prefixes = ("=", "+", "-", "@", "\t", "\r")
            for row in worksheet.iter_rows(min_row=2):
                for celda in row:
                    if isinstance(celda.value, str) and (
                        celda.data_type == "f" or celda.value.lstrip().startswith(formula_prefixes)
                    ):
                        celda.data_type = "s"
                        celda.number_format = "@"

            worksheet.merge_cells("A1:J1")
            worksheet.cell(row=1, column=1).value = msg
            cell = worksheet["A1"]
            cell.alignment = Alignment(wrap_text=True)

            lines = msg.split("\n")
            max_len = max(len(line) for line in lines)
            width = worksheet.column_dimensions[get_column_letter(cell.column)].width
            cell_height = int(max_len / width * 7)
            worksheet.row_dimensions[cell.row].height = cell_height
            worksheet.row_dimensions[1].height = cell_height

            max_with_col_b = 0
            for celda in worksheet["B"]:
                if len(str(celda.value)) > max_with_col_b:
                    max_with_col_b = len(str(celda.value))

            max_with_col_c = 0
            for celda in worksheet["C"]:
                if len(str(celda.value)) > max_with_col_c:
                    max_with_col_c = len(str(celda.value))

            worksheet.column_dimensions["A"].width = 19.5
            worksheet.column_dimensions["B"].width = max_with_col_b
            worksheet.column_dimensions["C"].width = max_with_col_c
            worksheet.column_dimensions["D"].width = 20
            worksheet.column_dimensions["E"].width = 20
            worksheet.column_dimensions["F"].width = 20
            worksheet.column_dimensions["G"].width = 20
            worksheet.column_dimensions["H"].width = 20
            worksheet.column_dimensions["I"].width = 20
            worksheet.column_dimensions["J"].width = 20
            worksheet.column_dimensions["K"].width = 20
            worksheet.column_dimensions["L"].width = 20
            worksheet.column_dimensions["M"].width = 20
            worksheet.column_dimensions["N"].width = 20
            worksheet.column_dimensions["O"].width = 20
    except Exception as e:
        logger.error(f"Error al generar el archivo excel: {e}")
        raise TransactionException(e)


def validate_delete_file(oae_id, rut):
    """
    Esta funcion compara el periodo activo de una OAE versus el archivo que se encuentre registrado
    en la tabla archivo_transacciones, según el resultado puede eliminarse el archivo.
    """
    transactions = Transactions()
    periodo_id_archivo = transactions.query_archivo_transacciones(oae_id)
    periodo_id_actual = transactions.query_periodo(oae_id)

    if periodo_id_archivo is None or periodo_id_actual is None:
        logger.info("Se mantiene el registro del archivo transaccion para la OAE")
        return "Sin acciones"

    elif periodo_id_archivo == periodo_id_actual:
        logger.info(
            "Se mantiene el registro del archivo transaccion para la OAE, ya que están dentro del mismo periodo"
        )
        return "Sin acciones"

    elif periodo_id_actual != periodo_id_archivo:
        logger.info(
            f"El archivo de transacciones de la {oae_id} ha cambiado de periodo, se eliminará el archivo asociado"
        )
        nombre_archivo = transactions.select_transaction_register(oae_id)
        delete_archivo_transaccion(oae_id, rut, nombre_archivo)
        return "Archivo eliminado"


def delete_archivo_transaccion(oae_id: int, rut: int, nombre_archivo):
    EXTENSION_XLSX = ".xlsx"
    PREFIX_CARGAS = "transacciones/cargas/"
    transactions = Transactions()

    logger.info(f"El nombre del archivo a eliminar es: {nombre_archivo}")

    try:
        transactions.delete_transaction_register(oae_id, rut)

        s3_actions.delete_s3_object(
            bucket_name=os.getenv("S3_BUCKET_NAME"),
            prefix=PREFIX_CARGAS + str(oae_id),
            file_name=(nombre_archivo) + EXTENSION_XLSX,
        )
        return "Archivo eliminado"
    except Exception:
        logger.exception(f"Error al eliminar el archivo")


class Transactions:
    def __init__(self):
        self.cpat = Schema("cpat")
        self.file_transactions_table = self.cpat.archivo_transacciones
        self.transactions_table = self.cpat.transacciones
        self.channels_table = self.cpat.canales
        self.procedures_table = self.cpat.procedimiento_administrativo
        self.questions_table = self.cpat.preguntas
        self.responses_table = self.cpat.respuestas
        self.alternatives_table = self.cpat.alternativas
        self.calendar_table = self.cpat.calendario
        self.institutions_table = self.cpat.instituciones
        self.period_institutions_table = self.cpat.periodos_instituciones
        self.period_table = self.cpat.periodos
        self.users_oae_profiles_table = self.cpat.usuarios_instituciones_perfiles
        self.access_table = self.cpat.accesos
        self.error_sql = "Error al ejecutar la consulta SQL: %s"
        self.error_query = "Error al ejecutar la query"
        self.excel_file = "transacciones.xlsx"
        self.hora_stgo = datetime.now(pytz.timezone("Chile/Continental"))
        self.hora_stgo_format = datetime.now(pytz.timezone("Chile/Continental")).strftime("%Y-%m-%d %H:%M:%S")

    def _db_conn(self, queries: list, oae: int = None):
        """
        Metodo para ejecutar queries en la base de datos.
        """
        logger.debug(f'Entrando al metodo "_db_conn" de la clase "{self.__class__.__name__}".')
        logger.debug(f'Valor del parametro "query": {queries}')
        response = None
        with DbConnector() as cursor:
            logger.debug("Se establece conexion con la base de datos")
            for query in queries:
                try:
                    cursor.execute(query)
                    logger.debug(f"Ejecutando {query}")
                except (
                    psycopg2.errors.UniqueViolation,
                    psycopg2.ProgrammingError,
                    psycopg2.errors.UndefinedTable,
                ) as e:
                    raise TransactionException(e)
                else:
                    if "select" in query.lower():
                        response = cursor.fetchall()
                    elif "delete" in query.lower():
                        response = cursor.fetchone()
        return response

    def _db_conn_insert_bulk(self, insert_query, records):
        """
        Metodo para insertar datos en la base de datos de forma masiva.
        """
        logger.debug(f'Entrando al metodo "_db_conn_insert_bulk" de la clase "{self.__class__.__name__}".')

        try:
            with DbConnector(return_cursor=True) as cursor:
                psycopg2.extras.execute_values(
                    cursor, insert_query, records.itertuples(index=False, name=None), page_size=10
                )
                return True
        except (psycopg2.errors.UniqueViolation, psycopg2.ProgrammingError, psycopg2.errors.UndefinedTable) as e:
            raise TransactionException(e)

    def save_transaction(self, body, oae):
        """
        Metodo para guardar una transaccion en la base de datos.
        """
        logger.info(f'Entrando al metodo "save_transaction" de la clase "{self.__class__.__name__}".')
        logger.debug(f'Valor del parametro "body": {body}')
        try:
            query_select = (
                Query.from_(self.file_transactions_table).select("*").where(self.file_transactions_table.oae == oae)
            )
            result = self._db_conn(queries=[query_select.get_sql()])
            if len(result) > 0:
                logger.error("Existe un registro duplicado")
                return False

            logger.info(f"No hay registro previo para la oae : {oae}")
            logger.info(
                f"Se ha generado un nuevo registro de transacción para la oae: {oae} con la siguiente informacion: {body}"
            )
            query = (
                Query.into(self.file_transactions_table)
                .columns(("nombre_archivo", "nombre_original", "rut", "oae", "fecha_subida", "periodo_id"))
                .insert(
                    (
                        body["nombre_archivo"],
                        body["nombre_original"],
                        body["rut"],
                        body["oae"],
                        str(self.hora_stgo_format),
                        body["periodo_id"],
                    )
                )
            )
            query_select = (
                Query.from_(self.file_transactions_table)
                .select("*")
                .where(self.file_transactions_table.nombre_archivo == body["nombre_archivo"])
            )
            result = self._db_conn(queries=[query.get_sql(), query_select.get_sql()])

        except Exception as e:
            logger.exception(self.error_sql % str(e))
            raise TransactionException(self.error_sql % str(e))

        # ToDo
        # enqueue_data(body['rut'], body['oae'], 'transacciones/subir', 1, 'periodo_1', body['nombre_archivo'], 'detalle', '200.54.22.11', '2023-10-28 19:04')

        return True

    def save_transactions_detail(self, content_df: pd.DataFrame, nombre_archivo: uuid.UUID, oae_id: int, rut: int):
        """
        Metodo para guardar transacciones en la base de datos
        """
        logger.info(f'Entrando al metodo "save_transactions_detail" de la clase "{self.__class__.__name__}".')

        logger.info(f"Recibiendo content {content_df} del tipo {type(content_df)}")

        # Si el mes es enero, las transacciones son del año anterior, sino del año en curso
        # year = generals.generate_date()
        # logger.debug(f'El año utilizado para las transacciones es: {year}')

        # Añadir las columnas al dataframe
        # content_df['id'] = str(nombre_archivo)
        # content_df['oae'] = oae_id
        # content_df['anio'] = year
        content_df.insert(loc=5, column="id", value=str(nombre_archivo))
        content_df.insert(loc=6, column="oae", value=oae_id)
        content_df["fecha_creacion"] = str(self.hora_stgo_format)
        content_df["fecha_actualizacion"] = str(self.hora_stgo_format)

        ids_a_buscar = content_df["codigo_procedimiento"].tolist()

        consulta_sql = (
            Query.from_(self.procedures_table)
            .select(self.procedures_table.codigo_procedimiento, self.procedures_table.id)
            .where(self.procedures_table.codigo_procedimiento.isin(ids_a_buscar))
        )

        resultado_ids_pa = self._db_conn(queries=[consulta_sql.get_sql()])
        ids_pa_df = pd.DataFrame(resultado_ids_pa)

        df_final = content_df.merge(ids_pa_df, on="codigo_procedimiento", how="left")
        logger.info("El dataframe a insertar en la tabla de transacciones es:")

        logger.debug(tabulate(df_final, headers="keys", tablefmt="psql"))

        insert_query = """
            INSERT INTO cpat.transacciones ("codigo_procedimiento", "nombre_procedimiento", "canal", "mes", "cantidad", "id", "oae", "anio", "fecha_creacion", "fecha_actualizacion", "id_procedimiento") VALUES %s
            on conflict ("codigo_procedimiento", "oae", "canal", "mes", "anio") do update
            SET id = EXCLUDED.id, cantidad = EXCLUDED.cantidad, fecha_actualizacion = EXCLUDED.fecha_actualizacion;
            """

        response = self._db_conn_insert_bulk(insert_query, df_final)

        if response != True:
            return False

        logger.info(f"El usuario rut: {rut} ha cargado transacciones para la oae: {oae_id}")
        return True

    def get_transactions(self, oae: int):
        """
        Metodo para  obtener todas las transacciones de una OAE.
        """
        logger.info(f'Entrando al metodo "get_transactions" de la clase "{self.__class__.__name__}".')
        anios_nombre = self.genera_meses_ordenados_transacciones("nombre")
        labels = [item.split("_")[0] for item in anios_nombre]
        anios = self.genera_meses_ordenados_transacciones("id")
        fecha_inicio = int(anios[0].split("_")[1]) * 100 + int(anios[0].split("_")[0])
        fecha_termino = int(anios[11].split("_")[1]) * 100 + int(anios[11].split("_")[0])
        anio_mes = self.transactions_table.anio * 100 + self.transactions_table.mes
        pregunta = self.select_question_trx()

        logger.info(f"ID PREGUNTA: {pregunta} TIPO {type(pregunta)}")

        # "Canal digital": ID 1, Q27-A98 | "Canal presencial": ID 2, Q27-A99 |
        # "Canal telefónico": ID 3, Q27-A100 | "Módulos de autoatención": ID 4, Q27-A101

        query_select = (
            Query.from_(self.transactions_table)
            .select(
                self.transactions_table.codigo_procedimiento,
                self.transactions_table.oae,
                self.transactions_table.anio,
                self.transactions_table.mes,
                self.transactions_table.canal,
                Case()
                .when(self.transactions_table.cantidad == -1, 0)
                .else_(self.transactions_table.cantidad)
                .as_("cantidad"),
            )
            .join(self.procedures_table, JoinType.left)
            .on(self.transactions_table.codigo_procedimiento == self.procedures_table.codigo_procedimiento)
            .join(self.responses_table, JoinType.left)
            .on(
                self.transactions_table.canal
                == Case()
                .when(self.responses_table.id_alternativa == 98, 1)
                .when(self.responses_table.id_alternativa == 99, 2)
                .when(self.responses_table.id_alternativa == 100, 3)
                .when(self.responses_table.id_alternativa == 101, 4)
                & (self.transactions_table.id_procedimiento == self.responses_table.id_procedimiento)
            )
            .where(
                (fn.Cast(self.transactions_table.oae, "integer") == oae)
                & (self.responses_table.id_pregunta == pregunta)
                & (anio_mes.between(fecha_inicio, fecha_termino))
                & (self.procedures_table.estado.isin(["Pendiente", "Completado"]))
            )
        )

        query_test = query_select.get_sql()
        logger.info(f"Query Test: {query_test}")
        data = self._db_conn(queries=[query_test])
        return {"datasets": data, "labels": labels}

    def generate_transactions_file(self, oae: int, rut: int):
        """
        Metodo para obtener todas las transacciones de una OAE y almacenarlas en S3 para el template de transacciones.
        """
        logger.info(f'Entrando al metodo "generate_transactions_file" de la clase "{self.__class__.__name__}".')
        logger.info(f"El usuario: {rut} de la oae: {oae} ha solicitado generar la plantilla de transacciones")

        # columnas genericas del reporte
        columnas_labels = ["codigo_procedimiento", "nombre_procedimiento", "canal"]
        columnas_data = ["codigo_procedimiento", "mes", "cantidad", "canal"]

        # Primero debo consultar si hay datos en PA para esta institución
        transactions = Transactions()
        cantidad_pa = transactions.count_procedures(oae)

        if cantidad_pa == 0:
            logger.debug("No hay Procedimientos administrativos registrados para esta institución.")
            return False

        query_labels, query = transactions.transactions_data(oae)
        df_a = pd.DataFrame(query_labels) if query_labels else pd.DataFrame(columns=columnas_labels)
        df_b = pd.DataFrame(query) if query else pd.DataFrame(columns=columnas_data)
        df_all_transactions = pd.merge(df_a, df_b, on=["codigo_procedimiento", "canal"], how="left")
        # df_all_transactions = pd.DataFrame(query)

        # Traer filas con NaN en B y C
        df_pa_sin_cantidades = df_all_transactions[df_all_transactions[["mes", "cantidad"]].isna().any(axis=1)]

        # Eliminar los na del df original
        df_all_transactions = df_all_transactions.dropna(subset=["mes", "cantidad"])

        # Rellenar con 0 los na de la columna cantidad
        df_pa_sin_cantidades["cantidad"] = df_pa_sin_cantidades["cantidad"].fillna(-10000)  # bandera

        # Rellenar con 'vacio' los meses con na
        df_pa_sin_cantidades["mes"] = df_pa_sin_cantidades["mes"].fillna("vacio")

        # Unir de vuelta a all_transaccions antes de pivotar
        df_all_transactions = pd.concat([df_all_transactions, df_pa_sin_cantidades])
        df_all_transactions = df_all_transactions.reset_index()

        cols_report = ["codigo_procedimiento", "nombre_procedimiento", "canal"]
        df_all_transactions["cantidad"] = df_all_transactions["cantidad"].astype(int)
        df_reporte = df_all_transactions.pivot_table(index=cols_report, columns="mes", values="cantidad", aggfunc="sum")
        df_reporte = df_reporte.reset_index()

        meses_ordenados = self.genera_meses_ordenados_transacciones("id")
        for mes_ in meses_ordenados:
            if mes_ not in df_reporte.columns:
                df_reporte[mes_] = None
        df_reporte = df_reporte[["codigo_procedimiento", "nombre_procedimiento", "canal"] + meses_ordenados]
        meses_ordenados_nombre = self.genera_meses_ordenados_transacciones(tipo="nombre")
        columnas_mes = [
            col for col in df_reporte.columns if col not in ["codigo_procedimiento", "nombre_procedimiento", "canal"]
        ]
        meses_ordenados_nombre = meses_ordenados_nombre[: len(columnas_mes)]
        nuevas_columnas = {col: meses_ordenados_nombre[i] for i, col in enumerate(columnas_mes)}
        valor_buscar = -1
        valor_reemplazar = "Sin información"
        df_reporte.replace(valor_buscar, valor_reemplazar, inplace=True)
        df_reporte = df_reporte.rename(columns=nuevas_columnas)
        msg = """
            Consideraciones para completar la planilla de transacciones:
            * Una transacción corresponde a un procedimiento administrativo u otra tramitación finalizada, es decir, que concluyó con una respuesta resolutiva favorable o desfavorable.
            * Cada transacción debe ser informada por mes y canal de atención, según lo declarado en CPAT.
            * Esta planilla no debe ser modificada. No puede agregarse ni eliminarse canales (filas) ni meses (columnas).
            * Todos los campos deben estar completados, es decir, no deben existir celdas en blanco. Si durante un período (mes) no hubo transacciones, debe informarse con "0".
            * En el caso de que no cuente con un registro de información de transacciones, se debe indicar "Sin información".
        """

        buffer = io.BytesIO()
        generate_excel_file_with_data(buffer, df_reporte, msg)
        data = buffer.getvalue()

        logger.debug(f"Data a subir a S3 : tipo {type(data)}")
        s3_actions.put_s3_object(
            data, os.getenv("S3_BUCKET_NAME"), "transacciones/descargas/" + str(oae), self.excel_file
        )
        return True

    def count_procedures(self, oae: int):
        """
        Metodo para consultar la cantidad de PA y sus canales asociados para una Institucion en la base de datos
        """
        logger.info(f'Entrando al metodo "count_procedures" de la clase "{self.__class__.__name__}".')

        pregunta = self.select_question_trx()

        logger.debug(f'Valor del parametro "oae": {oae} "id_pregunta: {pregunta}"')

        try:
            query_select = (
                Query.from_(self.procedures_table)
                .select(
                    self.procedures_table.codigo_procedimiento,
                    self.procedures_table.nombre_proceso_administrativo.as_("nombre_procedimiento"),
                    self.alternatives_table.labels,
                )
                .distinct()
                .join(self.responses_table)
                .on(self.procedures_table.id == self.responses_table.id_procedimiento)
                .join(self.alternatives_table)
                .on(self.responses_table.id_alternativa == self.alternatives_table.id_alternativa)
                .where(
                    (self.procedures_table.id_institucion == oae)
                    & (self.responses_table.id_pregunta == pregunta)
                    & (self.procedures_table.estado.isin(["Pendiente", "Completado"]))
                    & (self.procedures_table.codigo_procedimiento.isnotnull())
                )
            )
            # Subconsulta para el count
            count_query = Query.from_(query_select).select(fn.Count("*").as_("total_procedimientos"))
            response = self._db_conn(queries=[count_query.get_sql()])
            result_list = [dict(row) for row in response]
            row = result_list[0]
            if response:
                logger.debug(f"El total de procedimientos para la oae {oae} es {row['total_procedimientos']}")
                return row["total_procedimientos"]
        except Exception as e:
            logger.exception(self.error_sql % str(e))
            return self.error_query, 500

    def find_procedures(self, oae: int):
        """
        Metodo para obtener todos los procedimientos de una OAE y compararlas contra el archivo excel.
        """
        logger.info(f'Entrando al metodo "find_procedures" de la clase "{self.__class__.__name__}".')
        logger.info(f'Valor del parametro "oae": {oae}')

        pregunta = self.select_question_trx()

        try:
            query_select = (
                Query.from_(self.procedures_table)
                .select(
                    self.procedures_table.codigo_procedimiento,
                    self.procedures_table.nombre_proceso_administrativo.as_("nombre_procedimiento"),
                    Case()
                    .when(self.alternatives_table.id_alternativa == 98, "Canal digital")
                    .when(self.alternatives_table.id_alternativa == 99, "Canal presencial")
                    .when(self.alternatives_table.id_alternativa == 100, "Canal telefónico")
                    .when(self.alternatives_table.id_alternativa == 101, "Módulos de autoatención")
                    .else_(str(self.alternatives_table.id_alternativa))
                    .as_("canal"),
                )
                .join(self.responses_table)
                .on(self.procedures_table.id == self.responses_table.id_procedimiento)
                .join(self.alternatives_table)
                .on(self.responses_table.id_alternativa == self.alternatives_table.id_alternativa)
                .where(
                    (self.procedures_table.id_institucion == oae)
                    & (self.responses_table.id_pregunta == pregunta)
                    & (self.procedures_table.estado.isin(["Pendiente", "Completado"]))
                    & (self.procedures_table.codigo_procedimiento.isnotnull())
                )
                .groupby(
                    self.procedures_table.codigo_procedimiento,
                    self.procedures_table.nombre_proceso_administrativo,
                    self.alternatives_table.id_alternativa,
                )
            )
            logger.debug(f"Query Find Procedures: {query_select}")

            response = self._db_conn(queries=[query_select.get_sql()])
            logger.debug(f"Resultado de la query que busca los PA para una oae: {response}")
            datos = list(response)
            df = pd.DataFrame(datos)
            return df
        except Exception as e:
            logger.exception(self.error_sql % str(e))
            raise TransactionException(self.error_query, 500)

    def transactions_data(self, oae: int):
        logger.info(f"********* transactions_data")
        fecha_actual = datetime.now(pytz.timezone("Chile/Continental"))
        anio_actual = fecha_actual.year
        mes_actual = fecha_actual.month
        if mes_actual == 1:
            year = [anio_actual - 1]
        else:
            year = [anio_actual - 1, anio_actual]

        pregunta = self.select_question_trx()

        try:
            query_select_labels = (
                Query.from_(self.responses_table)
                .select(
                    self.procedures_table.codigo_procedimiento,
                    self.procedures_table.nombre_proceso_administrativo.as_("nombre_procedimiento"),
                    self.channels_table.canal,
                )
                .join(self.procedures_table, JoinType.inner)
                .on(self.responses_table.id_procedimiento == self.procedures_table.id)
                .join(self.channels_table, JoinType.inner)
                .on(self.channels_table.id_respuesta == self.responses_table.id_alternativa)
                .where(
                    (self.procedures_table.id_institucion == oae)
                    & (self.responses_table.id_pregunta == 27)
                    & (self.procedures_table.estado.isin(["Pendiente", "Completado"]))
                    & (self.procedures_table.codigo_procedimiento.isnotnull())
                )
            )

            logger.info(f"template query canales: {query_select_labels.get_sql()}")
            query_data = self._db_conn(queries=[query_select_labels.get_sql()])

            query_select = (
                Query.from_(self.procedures_table)
                .select(
                    self.procedures_table.codigo_procedimiento,
                    Case()
                    .when(self.transactions_table.mes.isnull(), None)
                    .else_(fn.Concat(self.transactions_table.mes, "_", self.transactions_table.anio))
                    .as_("mes"),
                    self.transactions_table.cantidad,
                    self.channels_table.canal,
                )
                .join(self.responses_table, JoinType.left)
                .on(self.procedures_table.id == self.responses_table.id_procedimiento)
                .join(self.transactions_table, JoinType.left)
                .on(
                    (self.procedures_table.codigo_procedimiento == self.transactions_table.codigo_procedimiento)
                    & self.responses_table.id_alternativa
                    == Case()
                    .when(self.transactions_table.canal == 1, 98)
                    .when(self.transactions_table.canal == 2, 99)
                    .when(self.transactions_table.canal == 3, 100)
                    .when(self.transactions_table.canal == 4, 101)
                )
                .join(self.channels_table, JoinType.left)
                .on(self.channels_table.id_respuesta == self.responses_table.id_alternativa)
                .join(self.calendar_table, JoinType.left)
                .on(self.calendar_table.id == self.transactions_table.mes)
                .where(
                    (self.procedures_table.id_institucion == oae)
                    & (self.responses_table.id_pregunta == pregunta)
                    & (self.procedures_table.estado.isin(["Pendiente", "Completado"]))
                    & ((self.transactions_table.anio.isin(year)) | (self.transactions_table.anio.isnull()))
                    & (self.procedures_table.codigo_procedimiento.isnotnull())
                )
            )
            query = self._db_conn(queries=[query_select.get_sql()])
            logger.info(f"template query data: {query_select.get_sql()}")
            logger.info(f"********* End transactions_data")
            return query_data, query
            # return query
        except Exception as e:
            logger.exception(self.error_sql % str(e))
            raise TransactionException(self.error_query, 500)

    def verify_file_exists(self, oae: int):
        """
        Verificar el archivo de transacciones. Simpre debe haber un solo archivo.
        """
        logger.info(f'Entrando al metodo "verify_file_exists" de la clase "{self.__class__.__name__}".')

        try:
            logger.debug("Preparando datos")
            table = self.file_transactions_table
            oae_table = table.oae
            rut_table = table.rut
            fecha_subida_table = table.fecha_subida
            nombre_archivo_table = table.nombre_archivo
            nombre_original_table = table.nombre_original
            logger.debug("Preparando query para buscar archivo de transacciones")
            query_select = (
                Query.from_(table)
                .select(nombre_original_table, fecha_subida_table, rut_table, nombre_archivo_table)
                .where(oae_table == int(oae))
            )

            logger.debug(query_select.get_sql())

            rows_query = self._db_conn(queries=[query_select.get_sql()])

            if len(rows_query) == 0:
                return {}

            logger.debug("Recuperando resultados")
            for transaction in rows_query:
                logger.info("archivo de transaccion")
                transaction["fecha_subida"] = transaction["fecha_subida"].strftime("%Y-%m-%d %H:%M:%S")
                parsed_query = json.dumps(transaction)
                parsed_query_dict = json.loads(parsed_query)
            return parsed_query_dict
        except Exception as e:
            logger.exception("Error al ejecutar la consulta SQL: " + str(e))
            raise TransactionException("Error al ejecutar consulta de archivo: %s", str(e))

    def delete_transaction_register(self, oae: int, rut: int):
        """
        Funcion para eliminar el registro de un archivo de transaccion.
        """
        logger.info(f'Entrando al metodo "delete_transaction_register" de la clase "{self.__class__.__name__}".')

        logger.info(
            f"{self.hora_stgo_format} El usuario: {rut} ha solicitado eliminar el archivo de transacciones de la oae: {oae}"
        )

        try:
            query_delete = (
                Query.from_(self.file_transactions_table).delete().where((self.file_transactions_table.oae == oae))
            )
            query = self._db_conn(queries=[query_delete.get_sql()])
            logger.debug(f"Query {query}")
            logger.info(
                f"{self.hora_stgo_format} El usuario: {rut} ha eliminado el archivo de transacciones de la oae: {oae}"
            )

        except psycopg2.ProgrammingError:
            logger.debug(f"Error en la base de datos.")
        except Exception as e:
            logger.exception(f"Error al eliminar las transacciones: {str(e)}")
            raise TransactionException(self.error_sql % str(e))

    def select_transaction_register(self, oae: int):
        """
        Funcion para obtener el nombre de un archivo de registro transaccion.
        """
        logger.info(f'Entrando al metodo "select_transaction_register" de la clase "{self.__class__.__name__}".')
        try:
            query_select = (
                Query.from_(self.file_transactions_table)
                .select(self.file_transactions_table.nombre_archivo)
                .where((self.file_transactions_table.oae == oae))
            )
            query = self._db_conn(queries=[query_select.get_sql()])
            logger.debug(f"Query {query}")
            if query:
                nombre_archivo = query[0]["nombre_archivo"]
                logger.info(f"El archivo asociado a la oae: {oae} lleva por nombre: {nombre_archivo}")
                return nombre_archivo
            else:
                logger.info(f"No hay archivo de transacciones asociado a la institucion: {oae}")
                return []
        except Exception as e:
            logger.exception(f"Error al obtener el nombre del archivo de transacciones: {str(e)}")
            raise TransactionException(self.error_sql % str(e))

    def select_question_trx(self):
        """
        Funcion para obtener el id de la pregunta de transacciones de la base de datos.
        Retorna el ID de la pregunta.
        """
        logger.info(f'Entrando al metodo "select_question_trx" de la clase "{self.__class__.__name__}".')
        try:
            query_select = (
                Query.from_(self.questions_table)
                .select(self.questions_table.id_pregunta)
                .where(
                    (self.questions_table.acciones == "DROP_TRANSACCIONES")
                    | (self.questions_table.acciones == '{ "trigger": "DROP_TRANSACCIONES"}')
                )
            )
            query = self._db_conn(queries=[query_select.get_sql()])
            logger.debug(f"Query {query}")
            pregunta = query[0]["id_pregunta"]
            logger.debug(f"El valor de la pregunta de transacciones es: {pregunta}")
            return pregunta

        except Exception as e:
            logger.exception(f"Error al obtener el id de la pregunta transacciones: {str(e)}")
            raise TransactionException(self.error_sql % str(e))

    def query_periodo(self, oae):
        """
        Funcion para obtener el periodo actual.
        Retorna el ID del periodo.
        """
        logger.info(f'Entrando al metodo "query_periodo" de la clase "{self.__class__.__name__}".')

        try:
            query_select = (
                Query.from_(self.period_table)
                .select(self.period_table.id)
                .join(self.period_institutions_table, JoinType.left)
                .on(self.period_table.id == self.period_institutions_table.periodo_id)
                .where(
                    (self.period_table.fecha_inicio <= self.hora_stgo_format)
                    & (self.period_table.fecha_fin >= self.hora_stgo_format)
                    & (self.period_institutions_table.oae_id == oae)
                    & (self.period_table.transacciones == True)
                )
            )

            query = self._db_conn(queries=[query_select.get_sql()])
            logger.debug(f"Query a ejecutar: {query_select.get_sql()}")
            if query:
                id_periodo = query[0]["id"]
                # logger.info(f'El periodo actual es el id: {id_periodo}')
                return id_periodo
        except Exception as e:
            logger.exception(f"Error al obtener el periodo: {str(e)}")
            raise TransactionException(self.error_sql % str(e))

    def query_archivo_transacciones(self, oae):
        """
        Funcion para obtener el archivo actual que tiene una OAE.
        """
        try:
            query_select = (
                Query.from_(self.file_transactions_table)
                .select(self.file_transactions_table.periodo_id)
                .where((self.file_transactions_table.oae == oae))
            )
            query = self._db_conn(queries=[query_select.get_sql()])
            logger.debug(f"Query a ejecutar: {query_select.get_sql()}")
            if query:
                periodo_id = query[0]["periodo_id"]
                # logger.info(f'El periodo registrado para el archivo de transacciones actual es: {id}')
                return periodo_id
        except Exception as e:
            logger.exception(f"Error al obtener el periodo: {str(e)}")
            raise TransactionException(self.error_sql % str(e))

    def query_cantidad_pa_transacciones(self, oae):
        """
        Funcion para comparar si la cantidad de Procedimientos administrativos en transacciones
        """
        logger.info(f'Entrando al metodo "query_cantidad_pa_transacciones" de la clase "{self.__class__.__name__}".')
        year = generals.generate_date()

        try:
            query_select = (
                Query.from_(self.transactions_table)
                .select(self.transactions_table.codigo_procedimiento)
                .distinct()
                .where((self.transactions_table.oae == oae) & (self.transactions_table.anio == year))
            )
            count_query = Query.from_(query_select).select(fn.Count("*").as_("cantidad_procedimientos"))
            response = self._db_conn(queries=[count_query.get_sql()])

            if response:
                cantidad_pa = response[0]["cantidad_procedimientos"]
                return cantidad_pa
        except Exception as e:
            logger.exception(f"Error al obtener el periodo: {str(e)}")
            raise TransactionException(self.error_sql % str(e))

    def query_all_institutions(self, oae, perfil_id):
        """
        Funcion para obtener todas las OAE del sistema CPAT, excepcion Invitado Ministerial la cual tiene filtro
        """
        logger.info(f'Entrando al metodo "query_all_institutions" de la clase "{self.__class__.__name__}".')

        try:
            query_select = (
                Query.from_(self.institutions_table)
                .select(self.institutions_table.id, self.institutions_table.descripcion)
                .orderby(self.institutions_table.descripcion, order=Order.asc)
                .where(self.institutions_table.tipo != "Ministerio")
            )
            if perfil_id == 7:
                query_select = query_select.where(self.institutions_table.padre == oae)

            query_data = self._db_conn(queries=[query_select.get_sql()])
            json_data = [{"id": item["id"], "descripcion": item["descripcion"]} for item in query_data]
            json_string = json.dumps(json_data, indent=4)
            return json_string

        except Exception as e:
            logger.exception(f"Error al obtener los datos: {str(e)}")
            raise TransactionException(self.error_sql % str(e))

    def valida_perfil(self, rut, oae, perfil):
        """
        Funcion para validar el perfil de un usuario a partir de su rut.
        """
        logger.info(f'Entrando al metodo "query_perfil" de la clase "{self.__class__.__name__}".')
        try:
            if perfil == 1:
                logger.info("es un admin, tiene permisos para eliminar")
                return True
            else:
                logger.info("NO es un admin, tengo que evaluar permisos para eliminar")
                query_select = (
                    Query.from_(self.users_oae_profiles_table)
                    .select(self.users_oae_profiles_table.perfil_id)
                    .where(
                        (self.users_oae_profiles_table.rut == rut)
                        & (self.users_oae_profiles_table.oae_id == oae)
                        & (self.users_oae_profiles_table.perfil_id == perfil)
                    )
                )
                query = self._db_conn(queries=[query_select.get_sql()])
                if query:
                    perfil = query[0]["perfil_id"]
                    logger.info(f"El perfil proporcionado es valido")
                    return True
        except Exception as e:
            logger.exception(f"Error al validar el perfil del usuario: {str(e)}")
            raise TransactionException(self.error_sql % str(e))

    def valida_permisos(self, perfil):
        """
        Funcion para validar los permisos que tiene un perfil sobre los distintos
        servicios de transacciones. El ID del modulo es 5.
        """
        modulo = 5
        logger.info(f'Entrando al metodo "valida permisos" de la clase "{self.__class__.__name__}".')
        try:
            query_select = (
                Query.from_(self.access_table)
                .select(
                    self.access_table.perfil_id,
                    self.access_table.modulo_id,
                    self.access_table.ver,
                    self.access_table.agregar,
                    self.access_table.borrar,
                    self.access_table.descargar,
                )
                .where((self.access_table.modulo_id == modulo) & (self.access_table.perfil_id == perfil))
            )
            query = self._db_conn(queries=[query_select.get_sql()])

            data = [dict(row) for row in query]
            data_diccionario = data[0]

            return json.dumps(data_diccionario)

        except Exception as e:
            logger.exception(f"Error al obtener el perfil id del usuario: {str(e)}")
            raise TransactionException(self.error_sql % str(e))

    def genera_meses_ordenados_transacciones(self, tipo="id"):
        mes_actual = self.hora_stgo.month
        mes_desfasado = mes_actual - 1
        anio_actual = self.hora_stgo.year
        meses = {
            "1": "enero",
            "2": "febrero",
            "3": "marzo",
            "4": "abril",
            "5": "mayo",
            "6": "junio",
            "7": "julio",
            "8": "agosto",
            "9": "septiembre",
            "10": "octubre",
            "11": "noviembre",
            "12": "diciembre",
        }

        meses_ordenados = []
        for i in range(1, 13):
            if mes_desfasado == 0:  # Si el mes es 0, cambia al año anterior y reinicia el mes a 12
                mes_desfasado = 12
                anio_actual -= 1
            mes = mes_desfasado if tipo == "id" else meses[str(mes_desfasado)]
            meses_ordenados.append(f"{mes}_{anio_actual}")
            mes_desfasado -= 1

        return meses_ordenados[::-1]

    """
    def valida_eliminacion_trx(self, oae):

        query_max_periodo = Query.from_(self.period_table).select(fn.Max(self.period_table.id))

        try:
            result_max_periodo = self._db_conn(queries=[query_max_periodo.get_sql()])
            periodo_id = result_max_periodo[0]['max']

            query_periodo_abierto = Query.from_(self.period_table).select(fn.Count(self.period_table.id)).where(
                (self.period_table.habilitado == True) & (self.period_table.transacciones == True) &
                (self.period_table.id == periodo_id))
            result_periodo_abierto = self._db_conn(queries=[query_periodo_abierto.get_sql()])

            if result_periodo_abierto[0]['count'] > 0:
                query_validacion = Query.from_(self.period_institutions_table).select(fn.Count(
                    self.period_institutions_table.periodo_id)).where(
                    (~self.period_institutions_table.estado.isin([2, 5, 7])) &
                    (self.period_institutions_table.periodo_id == periodo_id) &
                    (self.period_institutions_table.oae_id == oae))
                result_validacion = self._db_conn(queries=[query_validacion.get_sql()])
                if result_validacion[0] > 0:
                    return 1
            return 0
        except Exception as e:
            logger.exception(F"Error al validar: {str(e)}")
            return -1
    """
