import logging
from abc import ABC, abstractmethod
from itertools import groupby
from typing import Dict, FrozenSet, List, Tuple
from collections import OrderedDict
from backend.modules.reporte.config.common import BaseConfig
from backend.modules.reporte.service.constants import OAE_NAME, PA_CODE, MUNICIPALITY
from backend.shared.db_connector.connector import DbConnector
from backend.modules.reporte.utils.helpers import (
    generate_report_columns_from_template,
    get_current_year,
    sanitize_procedure_form,
    reorder_procedures_columns,
)
from backend.modules.reporte.utils.queries import (
    add_where_clause,
    get_question_ids,
    get_total_pa_counter,
    get_alternative_labels_dict,
)
from enum import Enum
import re
from sqlalchemy import text

TEMPLATES = BaseConfig.REPORTS_TEMPLATE_DIR

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class IDataProvider(ABC):
    """
    Abstract class for data providers.
    """

    columns = tuple()
    filters = {}
    supported_formats = ("CSV", "XLSX")

    @abstractmethod
    def get_data(self):
        """
        Abstract method for fetching data from a data source.
        """


class CAPFDataProvider(IDataProvider):
    """
    Concrete class for Consolidated of Administrative Procedures and
    Formalities Data Provider.
    """

    def __init__(self, filters: Dict = None):
        self.filters = filters or {}
        self.admin_view = "oae" not in self.filters  # Si 'oae' no esta en los filtros, tiene admin_view
        # Verdadero si 'oae' not in self.filters
        # logger.info(f"admin_view: {self.admin_view}")
        self.template = ""
        # Choose template based on admin_view
        if self.admin_view:
            self.template = f"{TEMPLATES}/capf_admin.xlsx"
        else:
            self.template = f"{TEMPLATES}/capf.xlsx"

        # Columns used to build the report
        self.columns = tuple(generate_report_columns_from_template(fp=self.template, sheet_name="Nomina"))

        # logger.info(f"columns: {self.columns}")

    def get_data(self) -> List[Dict]:
        """
        Implementation to fetch data from a data source for the Progress Status.
        """
        data = self._get_from_db()
        # logger.info(f"----> Returning data for CAPF: {data}")
        return data

    def __build_procedures_query(self) -> Tuple[str, List]:
        """
        Builds the SQL query to fetch the procedures and the parameters
        to be used in the query.

        :return: A tuple containing the SQL query and the parameters.

        Tables used:
        - cpat.procedimiento_administrativo pa
        - cpat.instituciones i

        Columns selected from the database:
            - pa.id as "ID"
            - pa.codigo_procedimiento as "Código del registro"
            - pa.nombre_proceso_administrativo as "Nombre del registro"
            - pa.tipo_procedimiento as "Tipo de registro"
            - i.descripcion as "Nombre del OAE"
        """
        # logger.info("Ingresando a __build_procedures_query.")
        # Filters
        institution_type = self.filters.get("institutions", "")  # If is present, the user is an administrator
        oae = self.filters.get("oae")  # If is present, the user is not an administrator

        # SQL
        # Change-log:
        # 26/12: se agrega logica para tipo_procedimiento
        # 3/1: se elimina Nombre del Ministerio y OAE cuenta con Indicador de la query
        procedures_query = """
        select pa.id as "ID"
            , pa.codigo_procedimiento as "Código del registro"
            , pa.nombre_proceso_administrativo as "Nombre del registro"
            ,CASE
                WHEN pa.tipo_procedimiento = 'PA' THEN 'Procedimiento FC'
                WHEN pa.tipo_procedimiento = 'PT' THEN 'Procedimiento FE'
                WHEN pa.tipo_procedimiento = 'TR' THEN 'Otras tramitaciones'
                ELSE pa.tipo_procedimiento
            END as "Tipo de registro"
            , pa.estado as "Estado"
            , i.descripcion as "Nombre del OAE"
        from cpat.procedimiento_administrativo pa
        join cpat.instituciones i on pa.id_institucion = i.id
        """
        where_conditions = []
        # sql_data = ()
        sql_data = []
        # Si es Municipio, filtrar por Municipio
        # Si no es Municipio, traer todos los tipo de instituciones
        if institution_type:
            # logger.info(f"{institution_type} == {MUNICIPALITY}")
            # operator = "=" if institution_type == MUNICIPALITY else "!="
            # operator = "=" if institution_type == MUNICIPALITY else "<>"
            # where_conditions.append(f"i.tipo {operator} %s")
            # sql_data.append(institution_type)

            if institution_type == MUNICIPALITY:
                where_conditions.append(f"i.tipo = %s")
                sql_data.append(institution_type)
            else:
                where_conditions.append(f"i.tipo <> %s")
                sql_data.append(MUNICIPALITY)

        elif oae:
            where_conditions.append("pa.id_institucion = %s")
            sql_data.append(oae)

        procedures_query = add_where_clause(query=procedures_query, conditions=where_conditions)
        procedures_query += """ order by pa.id asc;"""
        return procedures_query, sql_data

    def _get_from_db(self) -> Dict:
        """
        Performs the necessary queries to the database to get the information
        of each column.
        """
        # logger.info("Processing CAPF data...")
        db = DbConnector

        # SQL
        procedures_query, sql_data = self.__build_procedures_query()
        # Review the SQL query before executing it
        # logger.info("procedures_query:")
        # logger.info({procedures_query % tuple(sql_data)})
        procedure_form_answers_query = """
            select r.id_procedimiento as "ID", r.id_pregunta, r.id_alternativa, r.metadata
            from cpat.respuestas r
            join cpat.procedimiento_administrativo pa on r.id_procedimiento = pa.id
            join cpat.preguntas pr on r.id_pregunta = pr.id_pregunta
            where pa.id = any(%s) and r.id_pregunta = any(%s)
            order by r.id_procedimiento asc, pr.secuencia asc;
        """
        with db as con:
            # Get a list of question IDs excluding those less than or equal to 1
            question_ids = list(filter(lambda qid: qid > 1, get_question_ids()))
            # logger.info(f"question_ids: {question_ids}")

            # Procedures has the data from the PA and not the answers
            # procedures = con.execute(procedures_query, sql_data).fetchall()
            procedures = con.execute(procedures_query, tuple(sql_data)).fetchall()
            # logger.info(f"procedures quantity: {len(procedures)}")

            # Procedure_forms has the answers from the PA
            procedure_forms = con.execute(
                procedure_form_answers_query,
                [[procedure["ID"] for procedure in procedures], question_ids],
            ).fetchall()

            # logger.info(f"procedure_forms quantity: {len(procedure_forms)}")

            # Organize procedure forms by procedure ID using a dictionary
            grouped_procedure_forms = {}
            for form in procedure_forms:
                procedure_id = form.pop("ID")
                if procedure_id not in grouped_procedure_forms:
                    grouped_procedure_forms[procedure_id] = []
                grouped_procedure_forms[procedure_id].append(form)

            # logger.info(f"Grouped procedure forms (first 2 elements): {list(grouped_procedure_forms.items())[:2]}")

            # Now, prepare each procedure form to be added to the report
            matching = self._get_matching_columns_with_procedure_form()
            # logger.info(f"Matching (questions_labels): {matching}")
            alternative_labels = get_alternative_labels_dict()
            # logger.info(f"Alternative labels: {alternative_labels}")
            columns_id_interoperabilidad = [
                43,
                91,
                94,
                93,
                99,  # flujo interoperabilidad electrónica con la institución
                43,
                87,
                89,
                90,  # flujo se intercambia manualmente con la institución
                43,
                84,
                85,
                86,  # flujo se solicita a sus usuarios(as)
            ]

            # CRITICAL: time complexity of O(n) where n is the number of procedures
            # _________________________________________________________________ #
            sanitized_procedure_forms = sanitize_procedure_form(
                grouped_procedures=grouped_procedure_forms,
                questions_labels=matching,
                alternative_labels=alternative_labels,
                id_pregunta_multiple_columns=columns_id_interoperabilidad,
            )
            # logger.info(f"sanitized_procedure_forms: {sanitized_procedure_forms}")
            # _________________________________________________________________ #

            # Re-order the columns of the report
            # logger.info(f"Re-ordering columns...")
            ordered_procedure_forms = reorder_procedures_columns(sanitized_procedure_forms)

            # Add PA data besides answers
            updated_result = {}

            for pa_data in procedures:
                form_id = pa_data.pop("ID")
                if form_id in ordered_procedure_forms:
                    # Add procedures_data's data at the start
                    updated_result[form_id] = {**pa_data, **ordered_procedure_forms[form_id]}

        return updated_result

    def _get_matching_columns_with_procedure_form(self) -> Dict[str, int]:
        """
        Matches the columns of the report with the procedure form' questions.

        ### Returns:
        Dict[int, str]: A dictionary mapping question IDs to corresponding column indices.

        ### Example:
        >>> _get_matching_columns_with_procedure_form()
        >>> {2: 'Nombre del registro', 3: 'Descripción del registro'}
        """
        # Define a list of question IDs that correspond to the procedure form questions that
        # we want to match with the columns of the report.
        # Change-log
        # 23/11: 71 -> 105, 87 -> delete
        # 18/12: se agrega pregunta 88 a flujo de intercambio manual con la institución
        # 26/12: se cambia estructura de datos a diccionario id_prengunta: pregunta
        # 3/1: se quita la pregunta 2, nombre del registro, ya que se obtiene de build_procedures_query
        # 3/1: se quita la pregunta 1, Codigo, ya que se obtiene de __build_procedures_query()
        question_ids_label = {
            # identificacion
            3: "Descripción",
            4: "Área responsable",
            5: "Cargo del o la responsable",
            6: "Tipo de inicio",
            68: "Acto de inicio",
            69: "Acto de término",
            8: "Producto institucional relacionado",
            # marco_normativo
            9: "Número Ley",
            10: "URL de la Ley en LeyChile (Biblioteca del Congreso Nacional de Chile)",
            # 11: 'Otras fuentes normativas', 12: 'Tipo de fuente(s) normativa(s)',
            13: "Nombre de la fuente normativa",
            65: "URL de la otra fuente normativa",
            # usuarios(as)
            # 15: 'Pago asociado', 16: 'Tipo de moneda para realizar pago', 17: 'Monto a pagar',
            15: "Pago asociado",
            16: "Tipo de moneda y monto para realizar pago",
            18: "Tipo de usuario(a)",
            19: "Segmento de usuarios(as)",
            # 20: 'Relación con el Registro Social de Hogares (RSH) y/o con el Registro de Información Social (RIS) para la selección de sus usuarios',
            105: "Disponibilidad para su realización",
            109: "Programa social relacionado",
            # soporte electronico
            23: "Nivel de digitalización",
            24: "Fecha de digitalización",
            107: "Inicio de solicitud",
            26: "Canal(es) disponible(s) de atención",
            27: "Canal(es) transaccional(es)",
            28: "Tipo de expediente",
            29: "Acceso al expediente electrónico por parte de los(as) interesados(as)",
            30: "Número de plataformas electrónicas que intervienen en el soporte electrónico",
            32: "Alcance de las plataformas electrónicas que soportan el registro",
            62: "URL del inicio",
            63: "Ficha ChileAtiende relacionada",
            72: "URL de ficha ChileAtiende",
            100: "Plataforma o sistema utilizado para la digitalización",
            # identidad_digital
            33: "Mecanismo de autenticación digital",
            34: "Firma electrónica Avanzada",
            # notificaciones
            35: "Notificación(es) practicada(s)",
            36: "Etapa en la que se practica(n) la(s) notificación(es)",
            37: "Medio utilizado para notificar en la etapa de iniciación",
            73: "Medio utilizado para notificar en la etapa de instrucción",
            74: "Medio utilizado para notificar en la etapa de finalización",
            66: "Medio utilizado para enviar comunicaciones",
            67: "Medio utilizado para enviar comunicaciones personales o de seguimiento",
            # informacion_adicional
            61: "Opcionalmente se puede dejar cualquier información considerada relevante sobre este registro",
            ### datos_documentos ###
            101: "Medio utilizado para enviar comunicaciones oficiales entre órganos de la Administración del Estado",
            59: "Documento(s) notarial(es) ",
            60: "Nombre del documento notarial relacionado",
            42: "Dato, documentos(certificados) y/o expedientes en poder de otros órganos de la Administración del Estado",
            43: "Medio utilizado para obtener el dato, documento (certificado) y/o expediente",
            # flujo interoperabilidad electrónica con la institución
            91: "Indique medio utilizado para interoperar electrónicamente",
            94: "Identifique la institución con la que interopera el dato, documento (certificado) y/o expediente",
            93: "Seleccione institución que provee el dato, documento (certificado) y/o expediente a través de la PISEE",
            99: "Indique el nombre del dato o set de datos que interopera",
            # flujo se intercambia manualmente con la institución
            87: "Identifique la institución que provee el dato, documento (certificado) y/o expediente que se intercambia manualmente",
            88: "Tipo de información que se intercambia manualmente",
            89: "Identifique el documento (certificado) que se intercambia manualmente",
            90: "Indique el nombre del documento (certificado) que intercambia manualmente",
            # flujo se solicita a sus usuarios(as)
            84: "Identifique la institución que provee el dato, documento (certificado) y/o expediente que se solicita a los usuarios",
            85: "Identifique el documento (certificado) que solicita a los usuarios",
            86: "Nombre del dato, documento (certificado) y/o expediente que solicita a los usuarios",
        }
        # Create a dictionary mapping each question ID to the corresponding column index
        # using a dictionary comprehension and the zip function
        # Note: The columns are assumed to start from the 6th element (index 5) of the self.columns list
        # Las columnas varían según el template sea admin o no admin
        # if self.admin_view:
        # columns = self.columns[5:]
        # columns: ('Código del registro', 'Tipo de registro', 'Nombre del Ministerio', 'Nombre del OAE', 'El OAE cuenta con el Indicador de Transformación Digital',...)
        # else:
        #     columns = self.columns[2:]

        # logger.info(f"columns: {columns}")
        # delete keys from question_ids_label that are not in columns
        # question_ids_label = {key: question_ids_label[key] for key in question_ids_label.keys() & columns}

        return question_ids_label


class CTDataProvider(IDataProvider):
    """
    Concrete class for Consolidated of transactions Data Provider.
    """

    def __init__(self, filters: Dict = None):
        self.columns = tuple(generate_report_columns_from_template(fp=f"{TEMPLATES}/ct.xlsx", sheet_name="Resumen"))
        self.filters = filters or {}
        self.admin_view = "oae" not in self.filters

    def get_data(self) -> List[Dict]:
        """
        Implementation to fetch data from a data source for the Progress Status.
        """
        data = self._get_from_db()
        # logger.info(f"----> Returning data for CT: {data}")
        return data

    def __build_transactions_query(self) -> Tuple[str, List]:
        """
        Builds the SQL query to fetch the transactions.
        """
        # Filters
        institution_type = self.filters.get("institutions", "")  # If is present, the user is an administrator
        oae = self.filters.get("oae")  # If is present, the user is not an administrator
        year = self.filters.get("year")

        # SQL
        transactions_query = """
        select i.ministerio_seguimiento as "Ministerio", i.descripcion as "Nombre del OAE", tr.codigo_procedimiento as "Código del registro", tr.nombre_procedimiento as "Nombre del registro", pa.tipo_procedimiento as "Tipo del registro", pa.estado as "Estado del registro", c.canal as "Canal", cal.mes, tr.cantidad
        from cpat.transacciones tr
        join cpat.procedimiento_administrativo pa on tr.codigo_procedimiento = pa.codigo_procedimiento
        join cpat.instituciones i on tr.oae = i.id
        join cpat.calendario cal on tr.mes = cal.id
        join cpat.canales c on tr.canal = c.id
        """
        where_conditions = []
        sql_data = []
        if institution_type:
            operator = "=" if institution_type == MUNICIPALITY else "!="
            where_conditions.append(f"i.tipo {operator} %s")
            sql_data.append(institution_type)
        elif oae:
            where_conditions.append("tr.oae = %s")
            sql_data.append(oae)

        if year:
            where_conditions.append("tr.anio = %s")
            sql_data.append(year)

        transactions_query = add_where_clause(query=transactions_query, conditions=where_conditions)
        transactions_query += """ order by tr.codigo_procedimiento asc, tr.canal asc, tr.mes asc;"""
        return transactions_query, sql_data

    def _get_from_db(self) -> List[Dict]:
        """
        Performs the necessary queries to the database to get the information
        of each column.
        """
        data = []
        db = DbConnector
        transactions_query, sql_data = self.__build_transactions_query()
        with db as con:
            grouped_transactions_iter = groupby(
                con.execute(transactions_query, sql_data).fetchall() or [],
                key=lambda row: (row[PA_CODE], row["Canal"]),
            )
            for _, records in grouped_transactions_iter:
                base_record = dict.fromkeys(self.columns, "")
                base_record["Total"] = 0
                for index, record in enumerate(records):
                    month = str(record.pop("mes")).capitalize()
                    base_record[month] = record.pop("cantidad")
                    base_record["Total"] += base_record[month]
                    if index == 0:
                        base_record.update(record)

                data.append(base_record.copy())

        return data


class PSDataProvider(IDataProvider):
    """
    Concrete class for Progress Status Data Provider.
    """

    def __init__(self, filters: Dict = None):
        self.columns = tuple(generate_report_columns_from_template(fp=f"{TEMPLATES}/ps.xlsx", sheet_name="Resumen"))
        self.filters = filters or {}

    def get_data(self) -> List[Dict]:
        """
        Implementation to fetch data from a data source for the Progress Status.
        """
        data = self._get_from_db()
        # logger.info(f"----> Returning data for PS: {data}")
        return data

    def __build_institutions_query(self) -> Tuple[str, List]:
        """
        Builds the SQL query to fetch the institutions.
        """
        # Filters
        institution = self.filters.get("institutions", "")  # If is present, the user is an administrator
        year = self.filters.get("year")

        # SQL
        institutions_query = """
        select i.id as "OAE", i.codigo as "Código OAE", i.ministerio_seguimiento as "Ministerio OAE", i.descripcion as "Nombre del OAE", ep.estado as "Estado del envío del período", to_char(p.fecha_fin, 'YYYY/MM/DD HH:MM:SS') as "Fecha de envío", pf.etiqueta as "Responsable del envío",
        case when p.transacciones = true then 'Sí' else 'No' end as "Informa transacciones"
        from cpat.periodos_instituciones pi
        join cpat.instituciones i on pi.oae_id = i.id
        join cpat.periodos p on p.id = pi.periodo_id
        join cpat.perfiles pf on pf.id = p.perfil_cierre
        join cpat.estado_periodos ep on pi.estado = ep.id
        """
        where_clauses = []
        sql_data = []
        if institution:
            where_clauses.append("i.descripcion = %s")
            sql_data.append(institution)

        if year:
            where_clauses.append("EXTRACT(year from p.fecha_inicio) = %s")
            sql_data.append(year)

        institutions_query = add_where_clause(query=institutions_query, conditions=where_clauses)
        institutions_query += """ order by pi.oae_id asc;"""
        return institutions_query, sql_data

    def _get_from_db(self) -> List[Dict]:
        """
        Performs the necessary queries to the database to get the information
        of each column.
        """
        data = []
        db = DbConnector

        # SQL
        institutions_query, sql_data = self.__build_institutions_query()
        pa_counter_query = """
        select pa.id_institucion as "OAE", pa.tipo_procedimiento, count(*) as "Total"
        from cpat.procedimiento_administrativo pa
        join cpat.periodos_instituciones pi on pa.id_institucion = pi.oae_id
        where pi.oae_id = any(%s)
        group by pa.id_institucion, pa.tipo_procedimiento
        order by pa.id_institucion, pa.tipo_procedimiento;
        """
        with db as con:
            institutions = con.execute(institutions_query, sql_data).fetchall() or []
            institution_ids_iter = map(lambda item: item["OAE"], institutions)
            if institutions:
                pa_counters = con.execute(pa_counter_query, [list(institution_ids_iter)]).fetchall() or []
                grouped_pa_counter = groupby(pa_counters, key=lambda row: row["OAE"])
                counters = {
                    institution: dict(map(lambda row: (row["tipo_procedimiento"], row["Total"]), group))
                    for institution, group in grouped_pa_counter
                }
                for institution in institutions:
                    base_record = dict.fromkeys(self.columns, "")
                    institution_id = institution.pop("OAE")
                    institution_counter = counters.get(institution_id, {})
                    base_record["Total de trámites"] = institution_counter.pop("TR", 0)
                    base_record["Total de procedimientos administrativos"] = sum(institution_counter.values())
                    base_record.update(institution)
                    data.append(base_record.copy())

        return data


class DTIDataProvider(IDataProvider):
    def __init__(self, filters: Dict = None):
        self.template_path = f"{TEMPLATES}/dti.xlsx"
        self.filters = filters or {}
        self.sheets = ("Resumen", "Nomina")

    def get_data(self) -> List[Dict]:
        """
        Implementation to fetch data from a data source for the Progress Status.
        """
        data = self._get_from_db()
        # logger.info(f"----> Returning data for DTI: {data}")
        return data

    def _get_matching_columns_with_procedure_form(self, columns: tuple) -> Dict[str, int]:
        """
        Matches the columns of the report with the procedure forms.
        """
        # logger.info("Ingresando a _get_matching_columns_with_procedure_form.")
        # logger.info(f"columns: {columns}")
        # TODO: Missing question id for 'B'
        # Change-log:
        # 20/12: se elimina la pregunta con ID 70, representaba P9.Tipo de función en el formulario
        # 21/12: se cambia de orden la seccion de Required data and documents,
        #       se agrega el flujo de usuarios
        question_ids_label = {
            1: "Código Procedimiento",
            # 'A': 'P.1 \nTipo de registro',
            2: "Nombre",
            3: "Descripción",
            6: "Tipo de inicio",
            9: "Número Ley",
            10: "URL de la Ley en LeyChile (Biblioteca del Congreso Nacional de Chile)",
            18: "Tipo de usuario(a)",
            23: "Nivel de digitalización",
            30: "Número de plataformas electrónicas que intervienen en el soporte electrónico",
            32: "Alcance de las plataformas electrónicas que soportan el registro",
            62: "URL del inicio",
            33: "Mecanismo de autenticación digital",
            35: "Notificación(es) practicada(s)",
            36: "Etapa en la que se practica(n) la(s) notificación(es)",
            37: "Medio utilizado para notificar en la etapa de iniciación",
            73: "Medio utilizado para notificar en la etapa de instrucción",
            74: "Medio utilizado para notificar en la etapa de finalización",
            61: "Opcionalmente se puede dejar cualquier información considerada relevante sobre este registro",
            42: "Dato, documentos(certificados) y/o expedientes en poder de otros órganos de la Administración del Estado",
            43: "Medio utilizado para obtener el dato, documento (certificado) y/o expediente",
            91: "Indique medio utilizado para interoperar electrónicamente",
            94: "Identifique la institución con la que interopera el dato, documento (certificado) y/o expediente",
            93: "Seleccione institución que provee el dato, documento (certificado) y/o expediente a través de la PISEE",
            99: "Indique el nombre del dato o set de datos que interopera",
            87: "Identifique la institución que provee el dato, documento (certificado) y/o expediente que se intercambia manualmente",
            88: "Tipo de información que se intercambia manualmente",
            89: "Identifique el documento (certificado) que se intercambia manualmente",
            90: "Indique el nombre del documento (certificado) que intercambia manualmente",
            84: "Identifique la institución que provee el dato, documento (certificado) y/o expediente que se solicita a los usuarios",
            85: "Identifique el documento (certificado) que solicita a los usuarios",
            86: "Nombre del dato, documento (certificado) y/o expediente que solicita a los usuarios",
        }
        return question_ids_label

    def _get_payroll_sheet_data(self, db) -> Dict:
        """
        Performs the necessary queries to the database to get the information.
        """
        sheet_columns = tuple(
            generate_report_columns_from_template(fp=self.template_path, sheet_name=self.sheets[1], header_index=2)
        )
        sheet_data = []
        base_record = dict.fromkeys(sheet_columns, "")

        # Filters
        oae = self.filters.get("oae", "")  # If is present, the user is an administrator

        # SQL
        # Change-log:
        # 26/12: se agregan Tipo de registro y Estado del PA para el reporte
        procedures_query = """
        select pa.id as "ID",
            CASE
                WHEN pa.tipo_procedimiento = 'PA' THEN 'Procedimiento FC'
                WHEN pa.tipo_procedimiento = 'PT' THEN 'Procedimiento FE'
                WHEN pa.tipo_procedimiento = 'TR' THEN 'Otras tramitaciones'
                ELSE pa.tipo_procedimiento
            END as "P.1 \nTipo de registro",
		pa.estado as "Estado",
        pa.codigo_procedimiento as "P.0 \nCódigo del registro"
        from cpat.procedimiento_administrativo pa
        join cpat.instituciones i on pa.id_institucion = i.id
        where i.id = %s
        order by pa.id asc;
        """
        procedure_form_answers_query = """
        select r.id_procedimiento as "ID", r.id_pregunta, r.id_alternativa, r.metadata
        from cpat.respuestas r
        join cpat.procedimiento_administrativo pa on r.id_procedimiento = pa.id
        join cpat.preguntas pr on r.id_pregunta = pr.id_pregunta
        where pa.id = any(%s)
        order by r.id_procedimiento asc, pr.secuencia  asc;
        """
        with db as con:
            # logger.info(procedures_query % oae)
            procedures = con.execute(procedures_query, (oae,)).fetchall() or []
            # logger.info(f"procedures: {procedures}")
            pa_ids = [procedure["ID"] for procedure in procedures]
            # logger.info(f"pa_ids: {pa_ids}")
            # logger.info(procedure_form_answers_query % [pa_ids])
            procedure_forms = con.execute(procedure_form_answers_query, [pa_ids]).fetchall() or []
            # logger.info(f"procedure_forms: {procedure_forms}")

            # Organize procedure forms by procedure ID using a dictionary
            grouped_procedure_forms = {}
            for form in procedure_forms:
                procedure_id = form["ID"]
                if procedure_id not in grouped_procedure_forms:
                    grouped_procedure_forms[procedure_id] = []
                grouped_procedure_forms[procedure_id].append(form)

            # logger.info(f"Grouped procedure forms: {grouped_procedure_forms}")
            sanitized_procedure_forms = {}
            matching = self._get_matching_columns_with_procedure_form(sheet_columns)
            # logger.info(f"Matching (questions_labels): {matching}")
            alternative_labels = get_alternative_labels_dict()
            # logger.info(f"Alternative labels: {alternative_labels}")

            # TODO: review logic for question 43
            columns_id_interoperabilidad = [
                43,  # Medio
                91,
                94,
                93,
                99,  # flujo interoperabilidad electrónica con la institución
                87,
                88,
                89,
                90,  # flujo se intercambia manualmente con la institución
                84,
                85,
                86,  # flujo se solicita a sus usuarios(as)
            ]
            # _________________________________________________________________ #

            sanitized_procedure_forms = sanitize_procedure_form(
                grouped_procedures=grouped_procedure_forms,
                questions_labels=matching,
                alternative_labels=alternative_labels,
                id_pregunta_multiple_columns=columns_id_interoperabilidad,
            )
            # logger.info(f"sanitized_procedure_forms: {sanitized_procedure_forms}")

            # Add PA data besides answers
            updated_result = {}

            for pa_data in procedures:
                form_id = pa_data.pop("ID")
                if form_id in sanitized_procedure_forms:
                    # Add procedures_data's data at the start
                    updated_result[form_id] = {**pa_data, **sanitized_procedure_forms[form_id]}

        # logger.info(f"updated_result: {updated_result}")
        return updated_result

    def _get_summary_sheet_data(self, db) -> List:
        """
        Performs the necessary queries to the database to get the information
        """
        sheet_data = []
        # Filters
        oae = self.filters.get("oae", "")

        # SQL
        # Change-log:
        # 20/12: se agrega tipo de procedimiento PT (funcion especifica) a digital_procedures_query
        institutions_query = """
        select i.id as "ID", i.ministerio_seguimiento, i.descripcion
        from cpat.instituciones i
        where i.id = %s
        """
        profile_query = """
        select u.nombres, u.apellidos from cpat.usuarios u
        join cpat.usuarios_instituciones_perfiles uip on u.rut = uip.rut
        join cpat.perfiles p on uip.perfil_id = p.id
        where uip.oae_id = %s and p.id = 3
        """
        period_institutions_query = """
        select pi.fecha_cierre as "fecha" from cpat.periodos_instituciones pi where pi.oae_id = %s
        """
        digital_procedures_query = """
        select count(sq.id_procedimiento) from (
        select r.id_procedimiento, count(*)
        from cpat.procedimiento_administrativo pa
        left join cpat.respuestas r on pa.id = r.id_procedimiento
        where pa.id_institucion = %s and (r.id_alternativa in (88, 118, 213, 167, 132, 133)) and (pa.tipo_procedimiento in ('PA', 'PT') and pa.estado in ('Pendiente', 'Completado'))
        group by r.id_procedimiento
        ) as sq where sq.count = 5
        """
        with db as con:
            institution = con.execute(institutions_query, (oae,)).fetchone() or {}
            if institution:
                oae_id = institution.pop("ID")
                for value in institution.values():
                    sheet_data.append(value)

                profile = con.execute(profile_query, (oae_id,)).fetchone() or {}
                institutional_authority = f"{profile.get('nombres', '')} {profile.get('apellidos', '')}"
                sheet_data.append("Medir correctamente")
                sheet_data.append(institutional_authority)
                period_institution = con.execute(period_institutions_query, (oae_id,)).fetchone() or {}
                deadline = period_institution.get("fecha", "")
                digital_procedures_count = con.execute(digital_procedures_query, (oae_id,)).fetchone() or {}
                sheet_data.append(deadline)
                sheet_data.append("")
                sheet_data.append("")
                pa_counter = get_total_pa_counter(oae_filter=[oae_id], year=get_current_year())
                denominator = sum({value for key, value in pa_counter.items() if key != "TR"})
                numerator = digital_procedures_count.get("count", 0)
                sheet_data.append(numerator)
                sheet_data.append(denominator)
                try:
                    quotient = numerator / denominator
                except ZeroDivisionError:
                    percentage = "0%"
                else:
                    percentage = f"{quotient * 100:.2f}%"

                sheet_data.append(percentage)

        return sheet_data

    def _get_from_db(self):
        db = DbConnector
        return [self._get_summary_sheet_data(db), self._get_payroll_sheet_data(db)]


class PERFIL(Enum):
    ADMINISTRADOR = 1
    COORDINADOR = 6


class CAPFDataProviderCustom(IDataProvider):
    __nominas = {
        "codigo_ministerio": "Código Ministerio",
        "ministerio": "Ministerio",
        "codigo_institucion": "Código institución",
        "nombre_institucion": "Nombre institución",
        "id_institucion": "Id institución",
        "sigla": "Sigla",
        "tipo_institucion": "Tipo de institución",
        "detalle_tipo_institucion": "Detalle Tipo de institución",
        "indicador_transformacion_digital": "Pertenece al indicador de transformación digital?",
        "grupo_ltd": "Grupo LTD",
        "region": "Región",
        "tipologia_subdere": "Tipología SUBDERE",
        "validado_autoridad": "Validado por Autoridad",
        "validado_ctd": "Validado por CTD",
        "codigo_rnt": "Codigo RNT",
        "id_registro": "Id procedimiento",
        "codigo_registro": "Código del registro",
        "tipo_registro": "Tipo de registro",
        "nombre_registro": "Nombre del registro",
        "estado_registro": "Estado registro",
        "soporte_electronico": "Estándar Ley TD",
        "descripcion_registro": "Descripción del registro",
        "area_responsable": "Área responsable",
        "cargo_responsable": "Cargo del o la responsable",
        "tipo_inicio": "Tipo de inicio",
        "acto_inicio": "Acto de inicio",
        "acto_termino": "Acto de término",
        "producto": "Producto institucional relacionado",
        "numero_ley": "Número Ley",
        "url_ley": "URL de la Ley en LeyChile (Biblioteca del Congreso Nacional de Chile)",
        # 'otras_fuentes': 'Otras fuentes normativas',
        #'tipo_fuentenormativa': 'Tipo de fuente(s) normativa(s)',
        "pago_asociado": "Pago asociado",
        "tipo_moneda_monto": "Tipo de moneda y monto para realizar pago",
        # 'tipo_moneda': 'Tipo de moneda para realizar pago',
        # 'monto': 'Monto a pagar',
        "tipo_usuario": "Tipo de usuario(a)",
        "segmento_usuarios": "Segmento de usuarios(as)",
        # 'relacion_rsh': 'Relación con el Registro Social de Hogares (RSH) y/o con el Registro de Información Social (RIS) para la selección de sus usuarios',
        "disponibilidad": "Disponibilidad para su realización",
        "programa_social_relacionado": "Programa Social relacionado",
        "nivel_digitalizacion": "Nivel de digitalización",
        "fecha_digitalizacion": "Fecha de digitalización",
        "inicio_solicitud": "Ingreso de solicitudes",
        "canal_digital": "Canal digital - Canales de atención",
        "canal_presencial": "Canal presencial - Canales de atención",
        "canal_telefonico": "Canal telefónico - Canales de atención",
        "canal_autoatencion": "Módulos de autoatención - Canales de atención",
        "canal_transaccional_digital": "Canal digital - Canales transaccionales",
        "canal_transaccional_presencial": "Canal presencial - Canales transaccionales",
        "canal_transaccional_telefonico": "Canal telefónico - Canales transaccionales",
        "canal_transaccional_autoatencion": "Módulos de autoatención - Canales transaccionales",
        "tipo_expediente": "Tipo de expediente",
        "acceso_expediente": "Acceso al expediente electrónico por parte de los(as) interesados(as)",
        "exp_elect_digi_doc": "Cuenta con el protocolo de digitalización de documentos físicos",
        "exp_elect_repo_doc": "Cuenta con un repositorio documental estandarizado",
        "exp_elect_meta_doc": "Cuenta con metadatos para los documentos electrónicos",
        "exp_elect_meta_exp": "Cuenta con metadatos para los expedientes electrónicos",
        "exp_elect_gestor_exp": "Cuenta con un gestor de expedientes habilitado",
        "exp_elect_traza_exp": "Cuenta con registro de trazabilidad del expediente electrónico",
        "exp_elect_no_estd": "No cuento con estos estándares",
        "exp_elect_no_info": "No tengo información, el expediente electrónico es dispuesto por una plataforma",
        "url_inicio": "URL del inicio",
        "ficha_chileatiende": "Ficha ChileAtiende relacionada",
        "url_ficha_chileatiende": "URL de ficha ChileAtiende",
        "numero_plataformas_electronicas": "Número de plataformas electrónicas que intervienen en el soporte electrónico",
        "alcance_plataformas_electronicas": "Alcance de las plataformas electrónicas que soportan el registro",
        "plataforma_simple_saas": "Utiliza SIMPLE con modalidad Saas como plataforma para la digitalización",
        "plataforma_simple_onpremise": "Utiliza SIMPLE con modalidad On premise como plataforma para la digitalización",
        "plataforma_oae_interno": "Utiliza Plataformas desarrolladas por la institución (equipo propio) como plataforma para la digitalización",
        "plataforma_oae_externo": "Utiliza Plataformas desarrolladas por la institución (provisto externamente) como plataforma para la digitalización",
        "plataforma_transversales": "Utiliza  Plataformas transversales provistas por el Estado como plataforma para la digitalización",
        "autenticacion_no_utiliza": "No utiliza mecanismo de autenticación - Autenticación",
        "autenticacion_claveunica": "Utiliza ClaveÚnica - Autenticación",
        "autenticacion_clave_tributaria": "Utiliza Clave Tributaria - Autenticación",
        "autenticacion_mecanismo_propio": "Utiliza un mecanismo de autenticación propio - Autenticación",
        "autenticacion_funcionarios": "Mecanismo de autenticación digital para funcionarios",
        "autenticacion_mecanismo_propio_aprobado": "Utiliza un mecanismo de autenticación propio aprobado por SGD",
        "autenticacion_no_requiere": "No se requiere autenticar digitalmente al usuario",
        "firma_electronica": "Firma electrónica Avanzada",
        "notificaciones": "Notificación(es) practicada(s)",
        "etapa_inicio": "Tiene etapa Inicio",
        "etapa_instruccion": "Tiene etapa Instrucción",
        "etapa_finalizacion": "Tiene etapa Finalización",
        "medio_iniciacion": "Medio utilizado para notificar en la etapa de iniciación",
        "medio_instruccion": "Medio utilizado para notificar en la etapa de instrucción",
        "medio_finalizacion": "Medio utilizado para notificar en la etapa de finalización",
        "estado_notificacion": "Estado notificación",
        "medio_comunicaciones": "Medio utilizado para enviar comunicaciones",
        "medio_comunicaciones_personales": "Medio utilizado para enviar comunicaciones personales o de seguimiento",
        "datos_documentos_en_oae": "Dato, documentos(certificados) y/o expedientes en poder de otros órganos de la Administración del Estado",
        "estado_interop": "Estado interoperabilidad",
        "datos_documentos_en_oae_medio": "Medio utilizado para obtener el dato, documento (certificado) y/o expediente",
        "documento_notarial": "Documento(s) notarial(es)",
        "documento_notarial_nombre": "Nombre del documento notarial relacionado",
        "medio_comunicaciones_oficiales_oae": "Medio utilizado para enviar comunicaciones oficiales entre órganos de la Administración del Estado",
        "observaciones": "Opcionalmente se puede dejar cualquier información considerada relevante sobre este registro",
        "utiliza_notificador": "Utiliza Notificador SGD",
        "trx_notificacion": "Transacciones notificador año 2026",
        "fecha_creacion": "Fecha de creación",
        "fecha_actualizacion": "Fecha de actualización",
    }

    __marcos_normativos = {
        "codigo_procedimiento": "Código del registro",
        "nombre_proceso_administrativo": "Nombre del registro",
        "otra_fuente": "Otras fuentes normativas",
        "tipo_fuente": "Tipo de fuente normativa",
        "nombre_fuente": "Nombre de la fuente normativa",
        "url_fuente": "Url de la otra fuente normativa",
        "estado_procedimiento": "Estado",
        "id_procedimiento": "Id procedimiento",
        "codigo_rnt": "Código RNT",
        "codigo_institucion": "Código institución",
        "nombre_institucion": "Nombre institución",
        "region": "Región",
        "validado_autoridad": "Validado por la autoridad",
        "tipo_registro": "Tipo de registro",
        "grupo_ltd": "Grupo LTD",
        "tipo_institucion": "Tipo de institución",
    }

    __otros_documentos = {
        "codigo_procedimiento": "Código del registro",
        "nombre_proceso_administrativo": "Nombre del registro",
        "estado_procedimiento": "Estado",
        "datos": "Dato, documentos(certificados) y/o expedientes en poder de otros órganos de la Administración del Estado",
        "grupo_ltd": "Grupo LTD",
        "tipo_institucion": "Tipo de institución",
        "estado_interop": "Estado interoperabilidad",
        "medios": "Medio utilizado para obtener el dato, documento (certificado) y/o expediente",
        "institucion_usuarios": "Identifique la institución que provee el dato, documento (certificado) y/o expediente que se solicita a los usuarios",
        "documento_usuarios": "Identifique el documento (certificado) que solicita a los usuarios",
        "nombre_usuarios": "Nombre del dato, documento (certificado) y/o expediente que solicita a los usuarios",
        "institucion_manual": "Identifique la institución que provee el dato, documento (certificado) y/o expediente que se intercambia manualmente",
        "tipo_manual": "Tipo de información que se intercambia manualmente",
        "documento_manual": "Identifique el documento (certificado) que se intercambia manualmente",
        "nombre_manual": "Indique el nombre del documento (certificado) que intercambia manualmente",
        "dato_manual": "Indique el nombre del dato que intercambia manualmente (separados por coma)",
        "medio_interop": "Indique medio utilizado para interoperar electrónicamente",
        "institucion_proveedora": "Seleccione institución que provee el dato, documento (certificado) y/o expediente a través de la Red de Interoperabilidad del Estado",
        "servicio_web": "Seleccione el servicio web que consume a través de la Red de Interoperabilidad del Estado",
        "nombre_servicio_web": "Indique el nombre del servicio web consumido a través de Red de Interoperabilidad del Estado",
        "institucion_interopera": "Identifique la institución con la que interopera el dato, documento (certificado) y/o expediente",
        "nombre_set_de_datos": "Indique el nombre del dato o set de datos que interopera",
        "id_procedimiento": "Id Procedimiento",
        "codigo_rnt": "Código RNT",
        "codigo_institucion": "Código institución",
        "nombre_institucion": "Nombre institución",
        "indice": "Indice",
        "region": "Región",
        "validado_autoridad": "Validado por la autoridad",
        "tipo_registro": "Tipo de registro",
    }

    __pagos = {
        "codigo_institucion": "Código de la institución",
        "nombre_institucion": "Nombre de la institución",
        "grupo_ltd": "Grupo LTD",
        "region": "Región",
        "validado_autoridad": "Validado por Autoridad",
        "codigo_procedimiento": "Código del registro",
        "nombre_proceso_administrativo": "Nombre del registro",
        "tipo_registro": "Tipo de registro",
        "estado_procedimiento": "Estado",
        "pago_asociado": "Pago asociado",
        "tipo_moneda": "Tipo de moneda para realizar pago",
        "monto": "Monto",
        "id_procedimiento": "id_procedimiento",
        "codigo_rnt": "codigo_rnt",
    }

    __queries = [
        {
            "query": "SELECT * from cpat.f_nomina_pa(%s)",
            "nombre_hoja": "Nómina",
            "orden": __nominas,
            "columna_no_cosideradas": {
                "administrador": [
                    "Canal digital - Canales de atención",
                    "Canal presencial - Canales de atención",
                    "Canal telefónico - Canales de atención",
                    "Módulos de autoatención - Canales de atención",
                    "Medio utilizado para enviar comunicaciones",
                    "Medio utilizado para enviar comunicaciones personales o de seguimiento",
                    "Medio utilizado para obtener el dato, documento (certificado) y/o expediente",
                ],
                "general": [
                    "Código Ministerio",
                    "Ministerio",
                    "Código institución",
                    "Nombre institución",
                    "Id institución",
                    "Codigo RNT",
                    "Id procedimiento",
                    "Sigla",
                    "Tipo de institución",
                    "Detalle Tipo de institución",
                    "Pertenece al indicador de transformación digital?",
                    "Grupo LTD",
                    "Región",
                    "Tipología SUBDERE",
                    "Validado por Autoridad",
                    "Validado por CTD",
                    "Canal digital - Canales de atención",
                    "Canal presencial - Canales de atención",
                    "Canal telefónico - Canales de atención",
                    "Módulos de autoatención - Canales de atención",
                    "Medio utilizado para enviar comunicaciones",
                    "Medio utilizado para enviar comunicaciones personales o de seguimiento",
                    "Medio utilizado para obtener el dato, documento (certificado) y/o expediente",
                    "Validado por la autoridad",
                    "Grupo LTD",
                    "Estado interoperabilidad",
                    "Estado notificación",
                    "Soporte electrónico",
                    "Estándar Ley TD",
                    "Transacciones notificador año 2026",
                ],
            },
            "forzar_texto": {"Descripción del registro": "string"},
            "ordenar": True,
            "renombrar": True,
        },
        {
            "query": "SELECT * from cpat.f_marco_normativo(%s)",
            "nombre_hoja": "Marco Normativo",
            "orden": __marcos_normativos,
            "columna_no_cosideradas": {
                "administrador": [],
                "general": [
                    "Id procedimiento",
                    "Código RNT",
                    "Código institución",
                    "Nombre institución",
                    "Región",
                    "Validado por la autoridad",
                    "Tipo de registro",
                    "Grupo LTD",
                    "Tipo de institución",
                    "Estándar Ley TD",
                ],
            },
            "forzar_texto": {},
            "ordenar": True,
            "renombrar": True,
        },
        {
            "query": "SELECT * from cpat.f_documentos_requeridos(%s)",
            "nombre_hoja": "Otros Documentos Requeridos",
            "orden": __otros_documentos,
            "columna_no_cosideradas": {
                "administrador": [],
                "general": [
                    "Id Procedimiento",
                    "Código RNT",
                    "Código institución",
                    "Nombre institución",
                    "Indice",
                    "Región",
                    "Validado por la autoridad",
                    "Tipo de registro",
                    "Grupo LTD",
                    "Tipo de institución",
                    "Estado interoperabilidad",
                    "Estándar Ley TD",
                ],
            },
            "forzar_texto": {},
            "ordenar": True,
            "renombrar": True,
        },
        {
            "query": "select * from cpat.f_pagos(%s)",
            "nombre_hoja": "Pagos",
            "orden": __pagos,
            "columna_no_cosideradas": {"administrador": [], "general": ["id_procedimiento", "codigo_rnt"]},
            "forzar_texto": {},
            "ordenar": True,
            "renombrar": True,
        },
    ]

    def __init__(self, filters: Dict = None):
        self.id = filters["id"]
        self.perfil = filters["perfil"]
        self.institucion = filters["institutions"]
        self.provider = "CAPFDataProviderCustom"

    def get_data(self) -> List[Dict]:
        data = self._get_data_from_db()
        return data

    def _get_data_from_db(self):
        data_df = []
        db = DbConnector()
        administrador = False
        if int(self.perfil) == PERFIL.ADMINISTRADOR.value or int(self.perfil) == PERFIL.COORDINADOR.value:
            if self.institucion.lower() == "Municipalidad".lower():
                parametro = ["1", ""]
            else:
                parametro = ["0", ""]

            administrador = True
        else:
            parametro = ["", str(self.id)]

        for item in self.__queries:
            with db as con:
                with con.cursor() as cur:
                    query = item["query"]
                    if item["nombre_hoja"] == "Pagos":
                        parametro = ["", str(self.id), ""]
                    cur.execute(query, (parametro,))
                    # data = cur.fetchall()
                    data = []
                    for item_cur in cur:
                        data.append(item_cur)

                    columnas_eliminar = (
                        item["columna_no_cosideradas"]["administrador"]
                        if administrador is True
                        else item["columna_no_cosideradas"]["general"]
                    )

                    data_df.append(
                        {
                            "data": data,
                            "nombre_hoja": item["nombre_hoja"],
                            "orden": item["orden"],
                            "columna_no_cosideradas": columnas_eliminar,
                            "ordenar": item["ordenar"],
                            "renombrar": item["renombrar"],
                            "forzar_texto": item["forzar_texto"],
                        }
                    )
        return data_df


class PSDataProviderCustom(IDataProvider):
    __estado_avance = {
        "codigo_ministerio": "Código Ministerio",
        "ministerio": "Ministerio",
        "id_institucion": "Id institución",
        "codigo_institucion": "Código institución",
        "nombre_institucion": "Nombre institución",
        "sigla": "Sigla",
        "tipo_institucion": "Tipo de institución",
        "detalle_tipo_institucion": "Detalle Tipo de institución",
        "tiene_ctd": "¿Tiene CTD en CPAT?",
        "afecta_ltd": "OAE efecto a LTD",
        "seguimiento_ltd": "Tipo de seguimiento LTD",
        "codigo_seguimiento": "Código_seguimiento",
        "indicador_transformacion_digital": "Pertenece al indicador de transformación digital?",
        "grupo_ltd": "Grupo LTD",
        "region": "Región",
        "tipologia_subdere": "Tipología SUBDERE",
        "validado_autoridad": "Validado por Autoridad",
        "clasificacion_bid": "Clasificación BID",
        "fecha_validacion_autoridad": "Fecha de validación",
        "validado_ctd": "Validado por CTD",
        "procedimientos_administrativos": "Procedimientos administrativos",
        "otras_tramitaciones": "Otras tramitaciones",
        "total_procedimientos_administrativos_tramitaciones": "Total de procedimientos administrativos y otras tramitaciones",
        "procedimientos_administrativos_digitales": "Procedimientos administrativos digitales",
        "otras_tramitaciones_digitales": "Otras tramitaciones digitales",
        "total_procedimientos_administrativos_tramitaciones_digitales": "Total de procedimientos administrativos y otras tramitaciones digitales",
        "porcentaje_pa": "Porcentaje procedimientos administrativos digitales",
        "porcentaje_tr": "Porcentaje Otras tramitaciones digitales",
        "porcentaje_pa_tr": "Porcentaje procedimientos administrativos y otras tramitaciones digitales",
    }

    __queries = [
        {
            "query": "SELECT * from cpat.f_estado_avance(%s)",
            "nombre_hoja": "Estado avance",
            "orden": __estado_avance,
            "columna_no_cosideradas": [],
            "forzar_texto": {},
            "ordenar": True,
            "renombrar": True,
        }
    ]

    def __init__(self, filters: Dict = None):
        self.id = filters["id"]
        self.perfil = filters["perfil"]
        self.institucion = filters["institutions"]
        self.year = filters["year"]

    def get_data(self) -> List[Dict]:
        data = self._get_data_from_db()
        # logger.info(f"----> Returning data for PS: {data}")
        return data

    def _get_data_from_db(self):
        data_df = []
        db = DbConnector()

        parametro = [str(self.year)]
        for item in self.__queries:
            with db as con:
                with con.cursor() as cur:
                    query = item["query"]
                    cur.execute(query, (parametro,))
                    data = cur.fetchall()
                    bandera_subitem = True

                    for item in data:
                        indice = 0
                        identificador = 1
                        for subitem in item["estados_periodos"]:
                            nombre_periodo = subitem["periodo"]
                            if bandera_subitem:
                                self.__estado_avance["Estado " + nombre_periodo] = "Estado " + str(nombre_periodo)
                                self.__estado_avance["Fecha Cierre " + nombre_periodo] = "Fecha Cierre " + str(
                                    nombre_periodo
                                )
                                indice += 1

                            item["Estado " + nombre_periodo] = subitem["estado"]
                            item["Fecha Cierre " + nombre_periodo] = subitem["fecha_cierre"]
                            identificador += 1

                        if indice == len(item["estados_periodos"]) and bandera_subitem is True:
                            bandera_subitem = False

                    data_df.append(
                        {
                            "data": data,
                            "nombre_hoja": self.__queries[0]["nombre_hoja"],
                            "orden": self.__queries[0]["orden"],
                            "columna_no_cosideradas": self.__queries[0]["columna_no_cosideradas"],
                            "ordenar": self.__queries[0]["ordenar"],
                            "renombrar": self.__queries[0]["renombrar"],
                            "forzar_texto": self.__queries[0]["forzar_texto"],
                        }
                    )
        return data_df


class CDUDataProviderCustom(IDataProvider):
    """
    __query = "select CONCAT(u.rut,'-',u.digito_verificador) as rut, CONCAT(u.nombres,' ',u.apellidos) as nombres,"\
                "TO_CHAR(u.fecha_creacion::timestamp, 'dd-mm-yyyy HH24:MI') as fecha_creacion,"\
                "case WHEN u.estado = true THEN 'Activo' else null end as estado_usuario, u.correo,"\
                "case WHEN uip.primer_ingreso = true THEN 'Sí' else null end as primer_ingreso,"\
                "p.etiqueta as perfil, i.codigo as codigo_institucion, i.descripcion as institucion,"\
                "case when i.afecta_ltd = '0' then 'No' when i.afecta_ltd = '1' then 'Sí' else null end as afecta_ltd,"\
                "case when i.seguimiento_ltd = '0' then 'No aplica seguimiento' when i.seguimiento_ltd = '1' " \
              "then 'Seguimiento directo' when i.seguimiento_ltd = '2' then 'Seguimiento a través de subsecretarías' " \
              "when i.seguimiento_ltd = '3' then 'Seguimiento a través de otra entidad' else null end " \
              "as seguimiento_ltd, case when i.tipo = 'Municipalidad' then 'Municipalidad' else 'Nivel central' end " \
              "as tipo_institucion, case WHEN i.vigente = true THEN 'Activo' else null end as estado_institucion, " \
              "(select pc.codigo from cpat.instituciones pc where pc.id = i.padre) as codigo_ministerio, " \
              "(select p.descripcion from cpat.instituciones p where p.id = i.padre) as ministerio, " \
              "(select case WHEN p.vigente = true THEN 'Activo' else null end " \
              "from cpat.instituciones p where p.id = i.padre) as estado_ministerio from cpat.usuarios u " \
              "left join cpat.usuarios_instituciones_perfiles uip on u.rut = uip.rut " \
              "left join cpat.instituciones i on uip.oae_id = i.id " \
              "left join cpat.perfiles p on uip.perfil_id = p.id;"
    """

    __query = (
        "select CONCAT(u.rut,'-',u.digito_verificador) as rut, "
        "CONCAT(u.nombres,' ',u.apellidos) as nombres, "
        "TO_CHAR(u.fecha_creacion::timestamp, 'dd-mm-yyyy HH24:MI') as fecha_creacion, "
        "case WHEN u.estado = true THEN 'Activo' else null end as estado_usuario, "
        "u.correo, "
        "case WHEN uip.primer_ingreso = true THEN null else 'Sí' end as primer_ingreso, "
        "p.etiqueta as perfil, "
        "i.codigo as codigo_institucion, "
        "i.descripcion as institucion, "
        "case when i.afecta_ltd = '0' then 'No' when i.afecta_ltd = '1' then 'Sí' else null end as afecta_ltd, "
        "case when i.seguimiento_ltd = '0' then 'No aplica seguimiento' "
        "when i.seguimiento_ltd = '1' then 'Seguimiento directo' "
        "when i.seguimiento_ltd = '2' then 'Seguimiento a través de subsecretarías' "
        "when i.seguimiento_ltd = '3' then 'Seguimiento a través de otra entidad' "
        "else null end as seguimiento_ltd, "
        "case when i.tipo = 'Municipalidad' then 'Municipalidad' else 'Nivel central' end as tipo_institucion, "
        "case WHEN i.vigente = true THEN 'Activo' else null end as estado_institucion, "
        "(select pc.codigo from cpat.instituciones pc where pc.id = i.padre) as codigo_ministerio, "
        "(select p.descripcion from cpat.instituciones p where p.id = i.padre) as ministerio "
        "from cpat.usuarios u "
        "left join cpat.usuarios_instituciones_perfiles uip on u.rut = uip.rut "
        "left join cpat.instituciones i on uip.oae_id = i.id "
        "left join cpat.perfiles p on uip.perfil_id = p.id;"
    )
    __orden = {
        "rut": "Rut",
        "nombres": "Nombres",
        "fecha_creacion": "Fecha de creación",
        "estado_usuario": "Estado de usuario",
        "correo": "Correo",
        "primer_ingreso": "Primer inicio de sesión",
        "perfil": "Perfil",
        "codigo_institucion": "Código de institución",
        "institucion": "Institución",
        "afecta_ltd": "OAE afecto a LTD",
        "seguimiento_ltd": "Tipo de seguimiento LTD",
        "tipo_institucion": "Tipo de institución",
        "estado_institucion": "Estado de institución",
        "codigo_ministerio": "Código de ministerio",
        "ministerio": "Ministerio",
    }
    # "estado_ministerio": "Estado de ministerio"
    __queries = {
        "query": __query,
        "nombre_hoja": "Consolidado de Usuarios",
        "orden": __orden,
        "columna_no_cosideradas": [],
        "forzar_texto": {},
        "ordenar": True,
        "renombrar": True,
    }

    def __init__(self, filters: Dict = None):
        self.id = filters["id"]
        self.perfil = filters["perfil"]
        self.institucion = filters["institutions"]
        self.year = filters["year"]

    def get_data(self) -> List[Dict]:
        data = self._get_data_from_db()
        # logger.info(f"----> Returning data for PS: {data}")
        return data

    def _get_data_from_db(self):
        data_df = []
        db = DbConnector()

        with db as con:
            data = con.execute(
                self.__query,
            ).fetchall()

            data_df.append(
                {
                    "data": data,
                    "nombre_hoja": self.__queries["nombre_hoja"],
                    "orden": self.__queries["orden"],
                    "columna_no_cosideradas": self.__queries["columna_no_cosideradas"],
                    "ordenar": self.__queries["ordenar"],
                    "renombrar": self.__queries["renombrar"],
                    "forzar_texto": self.__queries["forzar_texto"],
                }
            )

        return data_df


class CTDataProviderCustom(IDataProvider):
    __orden_transacciones = {
        "codigo_institucion": "Código de la institución",
        "nombre_institucion": "Nombre de la institución",
        "codigo_registro": "Código del registro",
        "nombre_registro": "Nombre del registro",
        "estado_registro": "Estado del registro",
        "validado_autoridad": "Validado por Autoridad",
        "validado_ctd": "Validado por CTD",
        "vigencia_canal": "Vigencia Canal",
        "canal_transaccional": "Canal transaccional",
        "tipo_institucion": "Tipo Institución",
        "detalle_tipo_institucion": "Detalle Institución",
        "grupo_ltd": "Grupo LTD",
        "clasificacion_bid": "Clasificación LTD",
        "seguimiento_ltd": "Seguimiento LTD",
        "afecta_ltd": "Afecta a ley 21180",
        "sigla": "Sigla",
        "region": "Región",
        "tipologia_subdere": "Tipología Subdere",
        "estado_transaccion": "Estado Transacción",
        "enero": "Enero",
        "febrero": "Febrero",
        "marzo": "Marzo",
        "abril": "Abril",
        "mayo": "Mayo",
        "junio": "Junio",
        "julio": "Julio",
        "agosto": "Agosto",
        "septiembre": "Septiembre",
        "octubre": "Octubre",
        "noviembre": "Noviembre",
        "diciembre": "Diciembre",
        "total": "Total año",
    }

    __queries = [
        {
            "query": "SELECT * from cpat.f_transacciones(%s, %s, %s)",
            "nombre_hoja": "Transacciones",
            "orden": __orden_transacciones,
            "columna_no_cosideradas": {
                "administrador": ["id_registro"],
                "general": [
                    "Código de la institución",
                    "Nombre de la institución",
                    "id_registro",
                    "Estado del registro",
                    "Tipo Institución",
                    "Validado por Autoridad",
                    "Validado por CTD",
                    "Vigencia Canal",
                    "Detalle Institución",
                    "Grupo LTD",
                    "Clasificación LTD",
                    "Seguimiento LTD",
                    "Afecta a ley 21180",
                    "Sigla",
                    "Región",
                    "Tipología Subdere",
                    "Estado Transacción",
                ],
            },
            "forzar_texto": {},
            "ordenar": True,
            "renombrar": True,
            "protegido": False,
            "estilo_fila": [],
            "estilo_celdas_combinadas": [],
        }
    ]

    def __init__(self, filters: Dict = None):
        filters = filters or {}
        self.id = filters.get("id")
        self.year = filters.get("year")
        self.perfil = filters.get("perfil")
        self.institucion = filters.get("institutions") or ""

    def _perfil_id(self) -> int:
        try:
            return int(self.perfil)
        except (TypeError, ValueError):
            return 0

    def _is_admin_catalog(self) -> bool:
        perfil = self._perfil_id()
        return perfil in (PERFIL.ADMINISTRADOR.value, PERFIL.COORDINADOR.value)

    def write_report_file(self, output_path: str, file_format: str) -> int:
        from backend.modules.reporte.service.ct_export import (
            is_municipality_filter,
            write_ct_report,
        )

        spec = self.__queries[0]
        return write_ct_report(
            output_path=output_path,
            file_format=file_format,
            year=self.year,
            municipal=is_municipality_filter(self.institucion),
            oae_id=self.id,
            administrador=self._is_admin_catalog(),
            column_order=spec["orden"],
            drop_admin=spec["columna_no_cosideradas"]["administrador"],
            drop_general=spec["columna_no_cosideradas"]["general"],
        )

    def get_data(self) -> List[Dict]:
        data = self._get_data_from_db()
        # logger.info(f"----> Returning data for PS: {data}")
        return data

    def _get_data_from_db(self):
        from backend.modules.reporte.service.ct_export import (
            ct_sql_params,
            is_municipality_filter,
        )

        data_df = []
        db = DbConnector()
        administrador = self._is_admin_catalog()
        if administrador:
            parametro = ct_sql_params(self.year, is_municipality_filter(self.institucion), self.id, True)
        else:
            parametro = ct_sql_params(self.year, False, self.id, False)

        for item in self.__queries:
            with db as con:
                with con.cursor() as cur:
                    query = item["query"]
                    columnas_eliminar = (
                        item["columna_no_cosideradas"]["administrador"]
                        if administrador is True
                        else item["columna_no_cosideradas"]["general"]
                    )
                    try:
                        cur.execute(query, parametro)
                        data = cur.fetchall()
                        data_df.append(
                            {
                                "data": data,
                                "nombre_hoja": item["nombre_hoja"],
                                "orden": item["orden"],
                                "columna_no_cosideradas": columnas_eliminar,
                                "ordenar": item["ordenar"],
                                "renombrar": item["renombrar"],
                                "forzar_texto": item["forzar_texto"],
                                "protegido": item["protegido"],
                                "estilo_fila": item["estilo_fila"],
                                "estilo_celdas_combinadas": item["estilo_celdas_combinadas"],
                            }
                        )
                    except Exception as e:
                        logger.error(f"Error: {e}")
        return data_df


class CBDataProviderCustom(IDataProvider):
    __ttl_inst = [
        "Información Institucional",
        "Órgano de la administración del Estado (OAE)",
        "Coordinador/a de Transformación Digital",
        "Fecha de cierre",
        "Total de procedimientos administrativos de función específica",
        "Total de procedimientos administrativos de función específica con tipo de usuario persona natural y jurídica (se excluyen los procedimientos administrativos dirigidos exclusivamente a órganos de la administración del Estado)",
    ]

    __ttl_fc = [
        [
            "Estándar requerido para el procedimiento administrativo de función común con soporte electrónico",
            "Cumple",
            "Total",
            "Brecha identificada",
            "Recomendación general",
        ],
        "Total de procedimientos administrativos de función común que cumplen con todos los estándares en el CPAT",
        "Porcentaje de procedimientos admistrativos de función común con soporte electrónico",
    ]

    __ttl_fe = [
        [
            "Estándar requerido para el procedimiento administrativo de función específica",
            "Cumple",
            "Total",
            "Porcentaje de cumplimiento del estándar",
            "Descripción del cálculo de cumplimiento del estándar",
        ],
        "Total de procedimientos administrativos de función específica que cumple con todos los estándares en el CPAT",
        "Porcentaje de procedimientos administrativos de función específica que cumplen con todos los estándares en el CPAT",
    ]

    __ttl_tr = [
        [
            "Estándar requerido para las tramitaciones con soporte electrónico",
            "Cumple",
            "Total",
            "Brecha identificada",
            "Recomendación general",
        ],
        "Porcentaje de procedimientos administrativos de función común con soporte electrónico",
    ]

    __ttl_recomendaciones = [
        "Interoperar para obtener y/o entregar datos, documentos y expedientes de otros Órganos de la Administración del Estado",
        "Utilizar autenticación oficial mediante los mecanismos oficiales de ClaveÚnica y/o Clave Tributaria",
        "Enviar notificaciones por medios electrónicos",
        "Utilizar una o más plataformas  electrónicas (Inicio de solicitudes digitales)",
        "Contar con expediente electrónico que brinda acceso a los interesados",
        "Contar con expediente electrónico que brinda acceso a los interesados",
    ]

    __orden_brecha = {"key": "", "key2": "", "key3": "", "key4": "", "key5": ""}

    __queries = [
        {
            "query": """SELECT metadata from cpat.brechas_instituciones where id_periodo = %s and id_institucion = %s""",
            "nombre_hoja": "Diagnóstico",
            "orden": __orden_brecha,
            "columna_no_cosideradas": {"administrador": [], "general": []},
            "forzar_texto": {},
            "ordenar": True,
            "renombrar": False,
            "protegido": True,
            "estilos": {
                "columnas": [
                    {"id": 0, "estilo": {"width": 70, "align": "justify"}},
                    {"id": 1, "estilo": {"width": 20, "align": "center"}},
                    {"id": 2, "estilo": {"width": 20, "align": "center"}},
                    {"id": 3, "estilo": {"width": 50, "align": "center"}},
                    {"id": 4, "estilo": {"width": 120, "align": "left"}},
                ],
                "filas": [],
            },
            "estilo_fila": [
                {"fila": 1, "estilo": {"valign": "vcenter", "align": "left", "bold": True}},
                {"fila": 9, "estilo": {"valign": "vcenter", "align": "justify", "bold": True, "text_wrap": True}},
            ],
            "estilo_celdas_combinadas": [
                {"id_nombre_celda": None, "celda": "A1:E1", "estilo": {"align": "left", "bold": True}},
                {
                    "id_nombre_celda": None,
                    "celda": "A2:B2",
                    "indices": "0,0",
                    "estilo": {"align": "left", "bold": True},
                },
            ],
            "estilo_por_rango_celdas": [{"rango": "A10:E16", "estilo": {"bg_color": "#cfe2f3"}}],
            "estilo_width_columna": [
                {"columna_width": 50, "id_columna": 0, "text_valign": "vcenter", "text_align": "justify"},
                {"columna_width": 15, "id_columna": 1, "text_valign": "vcenter", "text_align": "justify"},
                {"columna_width": 15, "id_columna": 2, "text_valign": "vcenter", "text_align": "justify"},
                {"columna_width": 40, "id_columna": 3, "text_valign": "vcenter", "text_align": "justify"},
                {"columna_width": 120, "id_columna": 4, "text_valign": "vcenter", "text_align": "justify"},
            ],
        }
    ]

    """
    {"fila": 9, "estilo": {"valign": "center", "align": "justify", "bold": True, "text_wrap": True}}],
    "align": "justify"
    "estilo_fila": [{"fila": 1, "estilo": {"align": "left", "bold": True}},
                        {"fila": 11, "estilo": {"align": "left", "bold": True}},
                        {"fila": 20, "estilo": {"align": "left", "bold": True}},
                        {"fila": 21, "estilo": {"align": "left", "bold": True}},
                        {"fila": 24, "estilo": {"align": "left", "bold": True}},
                        {"fila": 21, "estilo": {"align": "left", "bold": True}},
                        {"fila": 33, "estilo": {"align": "left", "bold": True}},
                        {"fila": 34, "estilo": {"align": "left", "bold": True}},
                        {"fila": 37, "estilo": {"align": "left", "bold": True}},
                        {"fila": 39, "estilo": {"align": "left", "bold": True}}],
    "estilo_celdas_combinadas": [
            {"id_nombre_celda": None, "celda": "A1:E1", "estilo": {'align': 'left', 'bold': True}},
            {"id_nombre_celda": None, "celda": "A2:B2", "indices": "0,0", "estilo": {'align': 'left', 'bold': True}},
            {"id_nombre_celda": None, "celda": "B22:D22", "indices": "20,1",
                "estilo": {'align': 'center', 'bold': True}},
            {"id_nombre_celda": None, "celda": "B35:D35", "indices": "33,1",
                "estilo": {'align': 'center', 'bold': True}},
            {"id_nombre_celda": None, "celda": "B40:D40", "indices": "38,1",
                "estilo": {'align': 'center', 'bold': True}}],

    estilo_por_rango_celdas": [
            {"rango": "A12:E18", "estilo": {"bg_color": "#b7e1cd"}},
            {"rango": "A21:E22", "estilo": {"bg_color": "#b7e1cd"}},
            {"rango": "A25:E32", "estilo": {"bg_color": "#cfe2f3"}},
            {"rango": "A34:E35", "estilo": {"bg_color": "#cfe2f3"}},
            {"rango": "A38:E40", "estilo": {"bg_color": "#fdf2cc"}}],
    """

    def __init__(self, filters: Dict = None):
        self.periodo = filters["period"]
        self.institucion = filters["oae"]
        self.provider = "CBDataProviderCustom"

    def get_data(self) -> List[Dict]:
        data = self._get_data_from_db()
        # logger.info(f"----> Returning data for PS: {data}")
        return data

    def _get_data_from_db(self):
        data_df = []
        db = DbConnector()
        parametro = (int(self.periodo), int(self.institucion))

        for item in self.__queries:
            with db as con:
                with con.cursor() as cur:
                    query = item["query"]
                    try:
                        cur.execute(query, parametro)
                        data = cur.fetchall()

                        if data is None:
                            raise Exception("Error en la función de calculo brechas")
                        else:
                            data_df.append(
                                {
                                    "data": data[0]["metadata"],
                                    "nombre_hoja": item["nombre_hoja"],
                                    "orden": item["orden"],
                                    "columna_no_cosideradas": item["columna_no_cosideradas"],
                                    "ordenar": item["ordenar"],
                                    "renombrar": item["renombrar"],
                                    "forzar_texto": item["forzar_texto"],
                                    "protegido": item["protegido"],
                                    "estilo_fila": item["estilo_fila"],
                                    "estilo_celdas_combinadas": item["estilo_celdas_combinadas"],
                                    "estilo_por_rango_celdas": item["estilo_por_rango_celdas"],
                                    "estilo_width_columna": item["estilo_width_columna"],
                                }
                            )
                    except Exception as e:
                        logger.error(f"Error: {e}")
        return data_df

    def formatea_fila_rpt(self, key1=None, key2=None, key3=None, key4=None, key5=None):
        return {"key": key1, "key2": key2, "key3": key3, "key4": key4, "key5": key5}

    def generar_hojas_brechas(self, data):
        dt_brecha = []

        # INFO INSTITUCIONAL
        dt_brecha.append(self.formatea_fila_rpt(self.__ttl_inst[0]))
        dt_brecha.append(self.formatea_fila_rpt(self.__ttl_inst[1], data["gen_oae"]))
        dt_brecha.append(self.formatea_fila_rpt(self.__ttl_inst[2], data["gen_ctd"]))
        dt_brecha.append(self.formatea_fila_rpt(self.__ttl_inst[3], data["gen_fecha_cierre"]))
        dt_brecha.append(self.formatea_fila_rpt(self.__ttl_inst[4], data["gen_total_registros_fe_con_oae"]))
        dt_brecha.append(self.formatea_fila_rpt(self.__ttl_inst[5], data["gen_total_registros_fe_sin_oae"]))
        # dt_brecha.append(self.formatea_fila_rpt(self.__ttl_inst[6], data["gen_total_registros_tr"]))
        # dt_brecha.append(self.formatea_fila_rpt(self.__ttl_inst[7], data["gen_total_registros"]))
        dt_brecha.append(self.formatea_fila_rpt())
        dt_brecha.append(self.formatea_fila_rpt())

        """
        # FC
        dt_brecha.append(self.formatea_fila_rpt(self.__ttl_fc[0][0], self.__ttl_fc[0][1],
                                                self.__ttl_fc[0][2], self.__ttl_fc[0][3],
                                                self.__ttl_fc[0][4]))


        recomen_fc_interop = "Revisar hoja de recomendaciones" if int(data["fc_interop_brecha"]) > 0 else None

        dt_brecha.append(self.formatea_fila_rpt(data["fc_interop_estandar"],
                                                data["fc_interop_cumple"],
                                                data["fc_interop_total"],
                                                data["fc_interop_brecha"],
                                                recomen_fc_interop))


        recomen_fc_notif_elec = "Revisar hoja de recomendaciones" if int(data["fc_notif_electr_brecha"]) > 0 else None
        dt_brecha.append(self.formatea_fila_rpt(data["fc_notif_electr_estandar"],
                                                data["fc_notif_electr_cumple"],
                                                data["fc_notif_electr_total"],
                                                data["fc_notif_electr_brecha"],
                                                recomen_fc_notif_elec))

        recomen_fc_n5 = "Revisar hoja de recomendaciones" if int(data["fc_plataf_electr_nivel5_brecha"]) > 0 else None
        dt_brecha.append(self.formatea_fila_rpt(data["fc_plataf_electr_nivel5_estandar"],
                                                data["fc_plataf_electr_nivel5_cumple"],
                                                data["fc_plataf_electr_nivel5_total"],
                                                data["fc_plataf_electr_nivel5_brecha"],
                                                recomen_fc_n5))

        recomen_fc_ini = "Revisar hoja de recomendaciones" if int(data["fc_plataf_electr_ini_sol_brecha"]) > 0 else None
        dt_brecha.append(self.formatea_fila_rpt(data["fc_plataf_electr_ini_sol_estandar"],
                                                data["fc_plataf_electr_ini_sol_cumple"],
                                                data["fc_plataf_electr_ini_sol_total"],
                                                data["fc_plataf_electr_ini_sol_brecha"],
                                                recomen_fc_ini))

        recomen_fc_exp = "Revisar hoja de recomendaciones" if int(data["fc_exp_electr_accs_int_brecha"]) > 0 else None
        dt_brecha.append(self.formatea_fila_rpt(data["fc_exp_electr_accs_int_estandar"],
                                                data["fc_exp_electr_accs_int_cumple"],
                                                data["fc_exp_electr_accs_int_total"],
                                                data["fc_exp_electr_accs_int_brecha"],
                                                recomen_fc_exp))

        recomen_fc_env = "Revisar hoja de recomendaciones" if int(data["fc_env_electr_coms_oae_brecha"]) > 0 else None
        dt_brecha.append(self.formatea_fila_rpt(data["fc_env_electr_coms_oae_estandar"],
                                                data["fc_env_electr_coms_oae_cumple"],
                                                data["fc_env_electr_coms_oae_total"],
                                                data["fc_env_electr_coms_oae_brecha"],
                                                recomen_fc_env))
        dt_brecha.append(self.formatea_fila_rpt())
        dt_brecha.append(self.formatea_fila_rpt())
        dt_brecha.append(self.formatea_fila_rpt(self.__ttl_fc[1],
                                                data["fc_total_registro_cumple"],
                                                data["fc_total_registro_total"],
                                                data["fc_total_registro_brecha"],
                                                None))

        dt_brecha.append(self.formatea_fila_rpt(self.__ttl_fc[2], f'{data["fc_porcentaje"]}%'))
        dt_brecha.append(self.formatea_fila_rpt())
        dt_brecha.append(self.formatea_fila_rpt())
        """

        # FE
        dt_brecha.append(
            self.formatea_fila_rpt(
                self.__ttl_fe[0][0], self.__ttl_fe[0][1], self.__ttl_fe[0][2], self.__ttl_fe[0][3], self.__ttl_fe[0][4]
            )
        )

        # recomen_fe_cu = "Revisar hoja de recomendaciones" if int(data["fe_auth_cu_ct_brecha"]) > 0 else None
        dt_brecha.append(
            self.formatea_fila_rpt(
                data["fe_auth_cu_ct_estandar"],
                data["fe_auth_cu_ct_cumple"],
                data["fe_auth_cu_ct_total"],
                data["fe_auth_cu_ct_brecha_porcentaje"],
                data["auth_cu_ct_des_calculo"],
            )
        )

        # recomen_fe_interop = "Revisar hoja de recomendaciones" if int(data["fe_interop_brecha"]) > 0 else None
        dt_brecha.append(
            self.formatea_fila_rpt(
                data["fe_interop_estandar"],
                data["fe_interop_cumple"],
                data["fe_interop_total"],
                data["fe_interop_brecha_porcentaje"],
                data["interop_des_calculo"],
            )
        )

        # recomen_fe_notif_elec = "Revisar hoja de recomendaciones" if int(data["fe_notif_electr_brecha"]) > 0 else None
        dt_brecha.append(
            self.formatea_fila_rpt(
                data["fe_notif_electr_estandar"],
                data["fe_notif_electr_cumple"],
                data["fe_notif_electr_total"],
                data["fe_notif_electr_brecha_porcentaje"],
                data["notif_electr_des_calculo"],
            )
        )

        """
        recomen_fe_n5 = "Revisar hoja de recomendaciones" if int(data["fe_plataf_electr_nivel5_brecha"]) > 0 else None
        dt_brecha.append(self.formatea_fila_rpt(data["fe_plataf_electr_nivel5_estandar"],
                                                data["fe_plataf_electr_nivel5_cumple"],
                                                data["fe_plataf_electr_nivel5_total"],
                                                data["fe_plataf_electr_nivel5_brecha"],
                                                recomen_fe_n5))
        """

        # recomen_fe_ini = "Revisar hoja de recomendaciones" if int(data["fe_plataf_electr_ini_sol_brecha"]) > 0 else None
        dt_brecha.append(
            self.formatea_fila_rpt(
                data["fe_plataf_electr_ini_sol_estandar"],
                data["fe_plataf_electr_ini_sol_cumple"],
                data["fe_plataf_electr_ini_sol_total"],
                data["fe_plataf_electr_ini_sol_brecha_porcentaje"],
                data["plataf_electr_ini_sol_des_calculo"],
            )
        )

        # recomen_fe_exp = "Revisar hoja de recomendaciones" if int(data["fe_exp_electr_accs_int_brecha"]) > 0 else None
        dt_brecha.append(
            self.formatea_fila_rpt(
                data["fe_exp_electr_accs_int_estandar"],
                data["fe_exp_electr_accs_int_cumple"],
                data["fe_exp_electr_accs_int_total"],
                data["fe_exp_electr_accs_int_brecha_porcentaje"],
                data["exp_electr_accs_int_des_calculo"],
            )
        )

        # recomen_fe_oae = "Revisar hoja de recomendaciones" if int(data["fe_env_electr_coms_oae_brecha"]) > 0 else None
        dt_brecha.append(
            self.formatea_fila_rpt(
                data["fe_env_electr_coms_oae_estandar"],
                data["fe_env_electr_coms_oae_cumple"],
                data["fe_env_electr_coms_oae_total"],
                data["fe_env_electr_coms_oae_brecha_porcentaje"],
                data["env_electr_coms_oae_des_calculo"],
            )
        )
        dt_brecha.append(self.formatea_fila_rpt())

        """
        dt_brecha.append(self.formatea_fila_rpt(self.__ttl_fe[1],
                                                data["fe_total_registro_cumple"],
                                                data["fe_total_registro_total"],
                                                data["fe_total_registro_brecha"],
                                                None))

        dt_brecha.append(self.formatea_fila_rpt(self.__ttl_fe[2], f'{data["fe_porcentaje"]}%'))


        dt_brecha.append(self.formatea_fila_rpt())
        dt_brecha.append(self.formatea_fila_rpt())
        """
        """
        # TR
        dt_brecha.append(self.formatea_fila_rpt(self.__ttl_tr[0][0], self.__ttl_tr[0][1],
                                                self.__ttl_tr[0][2], self.__ttl_tr[0][3],
                                                self.__ttl_tr[0][4]))

        recomen_tr_n5 = "Revisar hoja de recomendaciones" if int(data["tr_plataf_electr_nivel5_brecha"]) > 0 else None
        dt_brecha.append(self.formatea_fila_rpt(data["tr_plataf_electr_nivel5_estandar"],
                                                data["tr_plataf_electr_nivel5_cumple"],
                                                data["tr_plataf_electr_nivel5_total"],
                                                data["tr_plataf_electr_nivel5_brecha"],
                                                recomen_tr_n5))
        dt_brecha.append(self.formatea_fila_rpt(self.__ttl_tr[1], f'{data["tr_porcentaje"]}%'))
        """
        return dt_brecha

    def genera_hoja_recomendaciones(self, data):

        dt_recomendacion = []
        # dt_recomendacion.append({"key": "Recomendaciones Generales", "key2": None})
        dt_recomendacion.append({"key": "Estándar", "key2": "Recomendación"})
        dt_recomendacion.append({"key": data["fe_auth_cu_ct_estandar"], "key2": data["auth_cu_ct_recomen"]})
        dt_recomendacion.append({"key": data["fe_interop_estandar"], "key2": data["interop_recomen"]})
        dt_recomendacion.append({"key": data["fe_notif_electr_estandar"], "key2": data["notif_electr_recomen"]})
        dt_recomendacion.append(
            {"key": data["fe_plataf_electr_ini_sol_estandar"], "key2": data["plataf_electr_ini_sol_recomen"]}
        )
        dt_recomendacion.append(
            {"key": data["fe_exp_electr_accs_int_estandar"], "key2": data["exp_electr_accs_int_recomen"]}
        )
        dt_recomendacion.append(
            {"key": data["fe_env_electr_coms_oae_estandar"], "key2": data["env_electr_coms_oae_recomen"]}
        )

        return dt_recomendacion


class HAPFDataProviderCustom(IDataProvider):
    __nominas = {
        "codigo_ministerio": "Código Ministerio",
        "ministerio": "Ministerio",
        "codigo_institucion": "Código institución",
        "nombre_institucion": "Nombre institución",
        "id_institucion": "Id institución",
        "sigla": "Sigla",
        "tipo_institucion": "Tipo de institución",
        "detalle_tipo_institucion": "Detalle Tipo de institución",
        "indicador_transformacion_digital": "Pertenece al indicador de transformación digital?",
        "grupo_ltd": "Grupo LTD",
        "region": "Región",
        "tipologia_subdere": "Tipología SUBDERE",
        "validado_autoridad": "Validado por Autoridad",
        "validado_ctd": "Validado por CTD",
        "codigo_rnt": "Codigo RNT",
        "id_registro": "Id procedimiento",
        "codigo_registro": "Código del registro",
        "nombre_registro": "Nombre del registro",
        "tipo_registro": "Tipo de registro",
        "estado_registro": "Estado registro",
        "soporte_electronico": "Estándar Ley TD",
        "descripcion_registro": "Descripción del registro",
        "area_responsable": "Área responsable",
        "cargo_responsable": "Cargo del o la responsable",
        "tipo_inicio": "Tipo de inicio",
        "acto_inicio": "Acto de inicio",
        "acto_termino": "Acto de término",
        "producto": "Producto institucional relacionado",
        "numero_ley": "Número Ley",
        "url_ley": "URL de la Ley en LeyChile (Biblioteca del Congreso Nacional de Chile)",
        # 'otras_fuentes': 'Otras fuentes normativas',
        #'tipo_fuentenormativa': 'Tipo de fuente(s) normativa(s)',
        "pago_asociado": "Pago asociado",
        "tipo_moneda_monto": "Tipo de moneda y monto para realizar pago",
        # 'tipo_moneda': 'Tipo de moneda para realizar pago',
        # 'monto': 'Monto a pagar',
        "tipo_usuario": "Tipo de usuario(a)",
        "segmento_usuarios": "Segmento de usuarios(as)",
        # 'relacion_rsh': 'Relación con el Registro Social de Hogares (RSH) y/o con el Registro de Información Social (RIS) para la selección de sus usuarios',
        "disponibilidad": "Disponibilidad para su realización",
        "programa_social_relacionado": "Programa Social relacionado",
        "nivel_digitalizacion": "Nivel de digitalización",
        "fecha_digitalizacion": "Fecha de digitalización",
        "inicio_solicitud": "Inicio de solicitud",
        "canal_digital": "Canal digital - Canales de atención",
        "canal_presencial": "Canal presencial - Canales de atención",
        "canal_telefonico": "Canal telefónico - Canales de atención",
        "canal_autoatencion": "Módulos de autoatención - Canales de atención",
        "canal_transaccional_digital": "Canal digital - Canales transaccionales",
        "canal_transaccional_presencial": "Canal presencial - Canales transaccionales",
        "canal_transaccional_telefonico": "Canal telefónico - Canales transaccionales",
        "canal_transaccional_autoatencion": "Módulos de autoatención - Canales transaccionales",
        "tipo_expediente": "Tipo de expediente",
        "acceso_expediente": "Acceso al expediente electrónico por parte de los(as) interesados(as)",
        "url_inicio": "URL del inicio",
        "ficha_chileatiende": "Ficha ChileAtiende relacionada",
        "url_ficha_chileatiende": "URL de ficha ChileAtiende",
        "numero_plataformas_electronicas": "Número de plataformas electrónicas que intervienen en el soporte electrónico",
        "alcance_plataformas_electronicas": "Alcance de las plataformas electrónicas que soportan el registro",
        "plataforma_simple_saas": "Utiliza SIMPLE con modalidad Saas como plataforma para la digitalización",
        "plataforma_simple_onpremise": "Utiliza SIMPLE con modalidad On premise como plataforma para la digitalización",
        "plataforma_oae_interno": "Utiliza Plataformas desarrolladas por la institución (equipo propio) como plataforma para la digitalización",
        "plataforma_oae_externo": "Utiliza Plataformas desarrolladas por la institución (provisto externamente) como plataforma para la digitalización",
        "plataforma_transversales": "Utiliza  Plataformas transversales provistas por el Estado como plataforma para la digitalización",
        "autenticacion_no_utiliza": "No utiliza mecanismo de autenticación - Autenticación",
        "autenticacion_claveunica": "Utiliza ClaveÚnica - Autenticación",
        "autenticacion_clave_tributaria": "Utiliza Clave Tributaria - Autenticación",
        "autenticacion_mecanismo_propio": "Utiliza un mecanismo de autenticación propio - Autenticación",
        "autenticacion_funcionarios": "Mecanismo de autenticación digital para funcionarios",
        "firma_electronica": "Firma electrónica Avanzada",
        "notificaciones": "Notificación(es) practicada(s)",
        "etapa_inicio": "Tiene etapa Inicio",
        "etapa_instruccion": "Tiene etapa Instrucción",
        "etapa_finalizacion": "Tiene etapa Finalización",
        "medio_iniciacion": "Medio utilizado para notificar en la etapa de iniciación",
        "medio_instruccion": "Medio utilizado para notificar en la etapa de instrucción",
        "medio_finalizacion": "Medio utilizado para notificar en la etapa de finalización",
        "medio_comunicaciones": "Medio utilizado para enviar comunicaciones",
        "medio_comunicaciones_personales": "Medio utilizado para enviar comunicaciones personales o de seguimiento",
        "datos_documentos_en_oae": "Dato, documentos(certificados) y/o expedientes en poder de otros órganos de la Administración del Estado",
        "datos_documentos_en_oae_medio": "Medio utilizado para obtener el dato, documento (certificado) y/o expediente",
        "documento_notarial": "Documento(s) notarial(es)",
        "documento_notarial_nombre": "Nombre del documento notarial relacionado",
        "medio_comunicaciones_oficiales_oae": "Medio utilizado para enviar comunicaciones oficiales entre órganos de la Administración del Estado",
        "observaciones": "Opcionalmente se puede dejar cualquier información considerada relevante sobre este registro",
        "fecha_creacion": "Fecha de creación",
        "fecha_actualizacion": "Fecha de actualización",
    }

    __marcos_normativos = {
        "codigo_procedimiento": "Código del registro",
        "nombre_proceso_administrativo": "Nombre del registro",
        "otra_fuente": "Otras fuentes normativas",
        "tipo_fuente": "Tipo de fuente normativa",
        "nombre_fuente": "Nombre de la fuente normativa",
        "url_fuente": "Url de la otra fuente normativa",
        "estado_procedimiento": "Estado",
        "id_procedimiento": "Id procedimiento",
        "codigo_rnt": "Código RNT",
        "codigo_institucion": "Código institución",
        "nombre_institucion": "Nombre institución",
        "region": "Región",
        "validado_autoridad": "Validado por la autoridad",
        "tipo_registro": "Tipo de registro",
        "grupo_ltd": "Grupo LTD",
    }

    __otros_documentos = {
        "medios": "Medio utilizado para obtener el dato, documento (certificado) y/o expediente",
        "institucion_usuarios": "Identifique la institución que provee el dato, documento (certificado) y/o expediente que se solicita a los usuarios",
        "documento_usuarios": "Identifique el documento (certificado) que solicita a los usuarios",
        "nombre_usuarios": "Nombre del dato, documento (certificado) y/o expediente que solicita a los usuarios",
        "institucion_manual": "Identifique la institución que provee el dato, documento (certificado) y/o expediente que se intercambia manualmente",
        "tipo_manual": "Tipo de información que se intercambia manualmente",
        "documento_manual": "Identifique el documento (certificado) que se intercambia manualmente",
        "nombre_manual": "Indique el nombre del documento (certificado) que intercambia manualmente",
        "dato_manual": "Indique el nombre del dato que intercambia manualmente (separados por coma)",
        "medio_interop": "Indique medio utilizado para interoperar electrónicamente",
        "institucion_proveedora": "Seleccione institución que provee el dato, documento (certificado) y/o expediente a través de la Red de Interoperabilidad del Estado",
        "servicio_web": "Seleccione el servicio web que consume a través de la Red de Interoperabilidad del Estado",
        "nombre_servicio_web": "Indique el nombre del servicio web consumido a través de Red de Interoperabilidad del Estado",
        "institucion_interopera": "Identifique la institución con la que interopera el dato, documento (certificado) y/o expediente",
        "nombre_set_de_datos": "Indique el nombre del dato o set de datos que interopera",
        "datos": "Dato, documentos(certificados) y/o expedientes en poder de otros órganos de la Administración del Estado",
        "codigo_procedimiento": "Código del registro",
        "nombre_proceso_administrativo": "Nombre del registro",
        "estado_procedimiento": "Estado",
        "id_procedimiento": "Id Procedimiento",
        "codigo_rnt": "Código RNT",
        "codigo_institucion": "Código institución",
        "nombre_institucion": "Nombre institución",
        "indice": "Indice",
        "region": "Región",
        "validado_autoridad": "Validado por la autoridad",
        "tipo_registro": "Tipo de registro",
        "grupo_ltd": "Grupo LTD",
    }

    __query = """select hist.* from historico.historicos_procedimientos as hist
            join cpat.instituciones as inst on hist.id_institucion = inst.id
            where hist.anio = %s
            and hist.mes = %s"""

    __queries = [
        {
            "orden": __nominas,
            "columna_no_cosideradas": {
                "administrador": [
                    "Canal digital - Canales de atención",
                    "Canal presencial - Canales de atención",
                    "Canal telefónico - Canales de atención",
                    "Módulos de autoatención - Canales de atención",
                    "Medio utilizado para enviar comunicaciones",
                    "Medio utilizado para enviar comunicaciones personales o de seguimiento",
                    "Medio utilizado para obtener el dato, documento (certificado) y/o expediente",
                    # 'Relación con el Registro Social de Hogares (RSH) y/o con el Registro de Información Social (RIS) para la selección de sus usuarios'
                ],
                "general": [
                    "Código Ministerio",
                    "Ministerio",
                    "Código institución",
                    "Nombre institución",
                    "Id institución",
                    "Codigo RNT",
                    "Id procedimiento",
                    "Sigla",
                    "Tipo de institución",
                    "Detalle Tipo de institución",
                    "Pertenece al indicador de transformación digital?",
                    "Grupo LTD",
                    "Región",
                    "Tipología SUBDERE",
                    "Validado por Autoridad",
                    "Validado por CTD",
                    "Canal digital - Canales de atención",
                    "Canal presencial - Canales de atención",
                    "Canal telefónico - Canales de atención",
                    "Módulos de autoatención - Canales de atención",
                    "Medio utilizado para enviar comunicaciones",
                    "Medio utilizado para enviar comunicaciones personales o de seguimiento",
                    "Medio utilizado para obtener el dato, documento (certificado) y/o expediente",
                    "Validado por la autoridad",
                    "Tipo de registro",
                    "Grupo LTD",
                    # 'Relación con el Registro Social de Hogares (RSH) y/o con el Registro de Información Social (RIS) para la selección de sus usuarios'
                ],
            },
            "forzar_texto": {"Descripción del registro": "string"},
            "ordenar": True,
            "renombrar": True,
        },
        {
            "orden": __marcos_normativos,
            "columna_no_cosideradas": {
                "administrador": [],
                "general": ["Id procedimiento", "Código RNT", "Código institución", "Nombre institución"],
            },
            "forzar_texto": {},
            "ordenar": True,
            "renombrar": True,
        },
        {
            "orden": __otros_documentos,
            "columna_no_cosideradas": {
                "administrador": [],
                "general": ["Id Procedimiento", "Código RNT", "Código institución", "Nombre institución", "Indice"],
            },
            "forzar_texto": {},
            "ordenar": True,
            "renombrar": True,
        },
    ]

    def __init__(self, filters: Dict = None):
        self.anio = filters["year"]
        self.mes = filters["month"]
        self.institucion = filters["institutions"]

    def get_data(self) -> List[Dict]:
        data = self._get_data_from_db()
        return data

    def _get_data_from_db(self):
        db = DbConnector()
        data_df = []
        data_nomina = []
        data_marco = []
        data_interop = []

        if self.institucion.lower() == "municipalidad":
            self.__query += " and LOWER(inst.tipo) in ('mun','municipalidad')"
        else:
            self.__query += " and LOWER(inst.tipo) not in ('mun','municipalidad')"

        with db as con:
            with con.cursor() as cur:
                cur.execute(self.__query, (self.anio, self.mes))
                for item in cur:
                    if item["nomina"]:
                        data_nomina.append(item["nomina"])

                    if item["interop"]:
                        for item_interop in item["interop"]:
                            if item_interop:
                                data_interop.append(item_interop)

                    if item["marco_normativo"]:
                        for item_marco in item["marco_normativo"]:
                            if item_marco:
                                data_marco.append(item_marco)

                    """
                    if item["pago"]:
                        data_nomina.append(item["pago"])
                    """

        data_df.append(
            {
                "data": data_nomina,
                "nombre_hoja": "Nomina",
                "orden": self.__nominas,
                "columna_no_cosideradas": self.__queries[0]["columna_no_cosideradas"],
                "ordenar": True,
                "renombrar": True,
                "forzar_texto": self.__queries[0]["forzar_texto"],
            }
        )

        data_df.append(
            {
                "data": data_marco,
                "nombre_hoja": "Marco Normativo",
                "orden": self.__marcos_normativos,
                "columna_no_cosideradas": self.__queries[1]["columna_no_cosideradas"],
                "ordenar": True,
                "renombrar": True,
                "forzar_texto": self.__queries[1]["forzar_texto"],
            }
        )

        data_df.append(
            {
                "data": data_interop,
                "nombre_hoja": "Otros Documentos Requeridos",
                "orden": self.__otros_documentos,
                "columna_no_cosideradas": self.__queries[2]["columna_no_cosideradas"],
                "ordenar": True,
                "renombrar": True,
                "forzar_texto": self.__queries[2]["forzar_texto"],
            }
        )
        return data_df


class CNADDataProviderCustom(IDataProvider):
    __query = "select * from cpat.f_nomina_pa(%s)"

    __orden = {
        "codigo_ministerio": "Código Ministerio",
        "ministerio": "Ministerio",
        "codigo_institucion": "Código institución",
        "nombre_institucion": "Nombre institución",
        "id_institucion": "Id institución",
        "sigla": "Sigla",
        "tipo_institucion": "Tipo de institución",
        "detalle_tipo_institucion": "Detalle Tipo de institución",
        "indicador_transformacion_digital": "Pertenece al indicador de transformación digital?",
        "grupo_ltd": "Grupo LTD",
        "clasificacion_bid": "Clasificación LTD",
        "seguimiento_ltd": "Seguimiento LTD",
        "afecta_ltd": "Afecta a ley 21180",
        "region": "Región",
        "tipologia_subdere": "Tipología SUBDERE",
        "validado_autoridad": "Validado por Autoridad",
        "validado_ctd": "Validado por CTD",
        "codigo_rnt": "Codigo RNT",
        "id_registro": "Id procedimiento",
        "codigo_registro": "Código del registro",
        "tipo_registro": "Tipo de registro",
        "nombre_registro": "Nombre del registro",
        "estado_registro": "Estado registro",
        "soporte_electronico": "Estándar Ley TD",
        "descripcion_registro": "Descripción del registro",
        "area_responsable": "Área responsable",
        "cargo_responsable": "Cargo del o la responsable",
        "tipo_inicio": "Tipo de inicio",
        "acto_inicio": "Acto de inicio",
        "acto_termino": "Acto de término",
        "producto": "Producto institucional relacionado",
        "numero_ley": "Número Ley",
        "url_ley": "URL de la Ley en LeyChile (Biblioteca del Congreso Nacional de Chile)",
        # 'otras_fuentes': 'Otras fuentes normativas',
        # 'tipo_fuentenormativa': 'Tipo de fuente(s) normativa(s)',
        "pago_asociado": "Pago asociado",
        "tipo_moneda_monto": "Tipo de moneda y monto para realizar pago",
        # 'tipo_moneda': 'Tipo de moneda para realizar pago',
        # 'monto': 'Monto a pagar',
        "tipo_usuario": "Tipo de usuario(a)",
        "segmento_usuarios": "Segmento de usuarios(as)",
        # 'relacion_rsh': 'Relación con el Registro Social de Hogares (RSH) y/o con el Registro de Información Social (RIS) para la selección de sus usuarios',
        "disponibilidad": "Disponibilidad para su realización",
        "programa_social_relacionado": "Programa Social relacionado",
        "nivel_digitalizacion": "Nivel de digitalización",
        "fecha_digitalizacion": "Fecha de digitalización",
        "inicio_solicitud": "Ingreso de solicitudes",
        "canal_digital": "Canal digital - Canales de atención",
        "canal_presencial": "Canal presencial - Canales de atención",
        "canal_telefonico": "Canal telefónico - Canales de atención",
        "canal_autoatencion": "Módulos de autoatención - Canales de atención",
        "canal_transaccional_digital": "Canal digital - Canales transaccionales",
        "canal_transaccional_presencial": "Canal presencial - Canales transaccionales",
        "canal_transaccional_telefonico": "Canal telefónico - Canales transaccionales",
        "canal_transaccional_autoatencion": "Módulos de autoatención - Canales transaccionales",
        "tipo_expediente": "Tipo de expediente",
        "acceso_expediente": "Acceso al expediente electrónico por parte de los(as) interesados(as)",
        "exp_elect_digi_doc": "Cuenta con el protocolo de digitalización de documentos físicos",
        "exp_elect_repo_doc": "Cuenta con un repositorio documental estandarizado",
        "exp_elect_meta_doc": "Cuenta con metadatos para los documentos electrónicos",
        "exp_elect_meta_exp": "Cuenta con metadatos para los expedientes electrónicos",
        "exp_elect_gestor_exp": "Cuenta con un gestor de expedientes habilitado",
        "exp_elect_traza_exp": "Cuenta con registro de trazabilidad del expediente electrónico",
        "exp_elect_no_estd": "No cuento con estos estándares",
        "exp_elect_no_info": "No tengo información, el expediente electrónico es dispuesto por una plataforma",
        "url_inicio": "URL del inicio",
        "ficha_chileatiende": "Ficha ChileAtiende relacionada",
        "url_ficha_chileatiende": "URL de ficha ChileAtiende",
        "numero_plataformas_electronicas": "Número de plataformas electrónicas que intervienen en el soporte electrónico",
        "alcance_plataformas_electronicas": "Alcance de las plataformas electrónicas que soportan el registro",
        "plataforma_simple_saas": "Utiliza SIMPLE con modalidad Saas como plataforma para la digitalización",
        "plataforma_simple_onpremise": "Utiliza SIMPLE con modalidad On premise como plataforma para la digitalización",
        "plataforma_oae_interno": "Utiliza Plataformas desarrolladas por la institución (equipo propio) como plataforma para la digitalización",
        "plataforma_oae_externo": "Utiliza Plataformas desarrolladas por la institución (provisto externamente) como plataforma para la digitalización",
        "plataforma_transversales": "Utiliza  Plataformas transversales provistas por el Estado como plataforma para la digitalización",
        "autenticacion_no_utiliza": "No utiliza mecanismo de autenticación - Autenticación",
        "autenticacion_claveunica": "Utiliza ClaveÚnica - Autenticación",
        "autenticacion_clave_tributaria": "Utiliza Clave Tributaria - Autenticación",
        "autenticacion_mecanismo_propio": "Utiliza un mecanismo de autenticación propio - Autenticación",
        "autenticacion_funcionarios": "Mecanismo de autenticación digital para funcionarios",
        "autenticacion_mecanismo_propio_aprobado": "Utiliza un mecanismo de autenticación propio aprobado por SGD",
        "autenticacion_no_requiere": "No se requiere autenticar digitalmente al usuario",
        "firma_electronica": "Firma electrónica Avanzada",
        "notificaciones": "Notificación(es) practicada(s)",
        "etapa_inicio": "Tiene etapa Inicio",
        "etapa_instruccion": "Tiene etapa Instrucción",
        "etapa_finalizacion": "Tiene etapa Finalización",
        "medio_iniciacion": "Medio utilizado para notificar en la etapa de iniciación",
        "medio_instruccion": "Medio utilizado para notificar en la etapa de instrucción",
        "medio_finalizacion": "Medio utilizado para notificar en la etapa de finalización",
        "estado_notificacion": "Estado notificación",
        "medio_comunicaciones": "Medio utilizado para enviar comunicaciones",
        "medio_comunicaciones_personales": "Medio utilizado para enviar comunicaciones personales o de seguimiento",
        "datos_documentos_en_oae": "Dato, documentos(certificados) y/o expedientes en poder de otros órganos de la Administración del Estado",
        "estado_interop": "Estado interoperabilidad",
        "datos_documentos_en_oae_medio": "Medio utilizado para obtener el dato, documento (certificado) y/o expediente",
        "documento_notarial": "Documento(s) notarial(es)",
        "documento_notarial_nombre": "Nombre del documento notarial relacionado",
        "medio_comunicaciones_oficiales_oae": "Medio utilizado para enviar comunicaciones oficiales entre órganos de la Administración del Estado",
        "observaciones": "Opcionalmente se puede dejar cualquier información considerada relevante sobre este registro",
        "utiliza_notificador": "Utiliza Notificador SGD",
        "trx_notificacion": "Transacciones notificador año 2026",
        "fecha_creacion": "Fecha de creación",
        "fecha_actualizacion": "Fecha de actualización",
    }

    __queries = {
        "query": __query,
        "nombre_hoja": "Nómina",
        "orden": __orden,
        "columna_no_cosideradas": [
            "Canal digital - Canales de atención",
            "Canal presencial - Canales de atención",
            "Canal telefónico - Canales de atención",
            "Módulos de autoatención - Canales de atención",
            "Medio utilizado para enviar comunicaciones",
            "Medio utilizado para enviar comunicaciones personales o de seguimiento",
            "Medio utilizado para obtener el dato, documento (certificado) y/o expediente",
        ],
        "forzar_texto": {},
        "ordenar": True,
        "renombrar": True,
    }

    def __init__(self, filters: Dict = None):
        self.id = filters["id"]
        self.perfil = filters["perfil"]
        self.institucion = filters["institutions"]
        self.year = filters["year"]

    def get_data(self) -> List[Dict]:
        data = self._get_data_from_db()
        # logger.info(f"----> Returning data for PS: {data}")
        return data

    def _get_data_from_db(self):
        data_df = []
        db = DbConnector()
        parametro = ["", "", ""]

        with db as con:
            data = data = con.execute(self.__query, (parametro,)).fetchall()
            data_df.append(
                {
                    "data": data,
                    "nombre_hoja": self.__queries["nombre_hoja"],
                    "orden": self.__queries["orden"],
                    "columna_no_cosideradas": self.__queries["columna_no_cosideradas"],
                    "ordenar": self.__queries["ordenar"],
                    "renombrar": self.__queries["renombrar"],
                    "forzar_texto": self.__queries["forzar_texto"],
                }
            )

        return data_df


class CMNADataProviderCustom(IDataProvider):
    __query = "select * from cpat.f_marco_normativo(%s)"

    __orden = {
        "codigo_procedimiento": "Código del registro",
        "nombre_proceso_administrativo": "Nombre del registro",
        "otra_fuente": "Otras fuentes normativas",
        "tipo_fuente": "Tipo de fuente normativa",
        "nombre_fuente": "Nombre de la fuente normativa",
        "url_fuente": "Url de la otra fuente normativa",
        "estado_procedimiento": "Estado",
        "id_procedimiento": "Id procedimiento",
        "codigo_rnt": "Código RNT",
        "codigo_institucion": "Código institución",
        "nombre_institucion": "Nombre institución",
        "region": "Región",
        "validado_autoridad": "Validado por la autoridad",
        "tipo_registro": "Tipo de registro",
        "grupo_ltd": "Grupo LTD",
        "clasificacion_bid": "Clasificación LTD",
        "seguimiento_ltd": "Seguimiento LTD",
        "afecta_ltd": "Afecta a ley 21180",
    }

    __queries = {
        "query": __query,
        "nombre_hoja": "Marco normativo",
        "orden": __orden,
        "columna_no_cosideradas": [],
        "forzar_texto": {},
        "ordenar": True,
        "renombrar": True,
    }

    def __init__(self, filters: Dict = None):
        self.id = filters["id"]
        self.perfil = filters["perfil"]
        self.institucion = filters["institutions"]
        self.year = filters["year"]

    def get_data(self) -> List[Dict]:
        data = self._get_data_from_db()
        # logger.info(f"----> Returning data for PS: {data}")
        return data

    def _get_data_from_db(self):
        data_df = []
        db = DbConnector()
        parametro = ["", "", ""]

        with db as con:
            data = con.execute(self.__query, (parametro,)).fetchall()

            data_df.append(
                {
                    "data": data,
                    "nombre_hoja": self.__queries["nombre_hoja"],
                    "orden": self.__queries["orden"],
                    "columna_no_cosideradas": self.__queries["columna_no_cosideradas"],
                    "ordenar": self.__queries["ordenar"],
                    "renombrar": self.__queries["renombrar"],
                    "forzar_texto": self.__queries["forzar_texto"],
                }
            )

        return data_df


class CDRADataProviderCustom(IDataProvider):
    __query = "select * from cpat.f_documentos_requeridos(%s)"

    __orden = {
        "codigo_procedimiento": "Código del registro",
        "nombre_proceso_administrativo": "Nombre del registro",
        "estado_procedimiento": "Estado",
        "grupo_ltd": "Grupo LTD",
        "clasificacion_bid": "Clasificación LTD",
        "seguimiento_ltd": "Seguimiento LTD",
        "afecta_ltd": "Afecta a ley 21180",
        "tipo_institucion": "Tipo de institución",
        "estado_interop": "Estado interoperabilidad",
        "medios": "Medio utilizado para obtener el dato, documento (certificado) y/o expediente",
        "institucion_usuarios": "Identifique la institución que provee el dato, documento (certificado) y/o expediente que se solicita a los usuarios",
        "documento_usuarios": "Identifique el documento (certificado) que solicita a los usuarios",
        "nombre_usuarios": "Nombre del dato, documento (certificado) y/o expediente que solicita a los usuarios",
        "institucion_manual": "Identifique la institución que provee el dato, documento (certificado) y/o expediente que se intercambia manualmente",
        "tipo_manual": "Tipo de información que se intercambia manualmente",
        "documento_manual": "Identifique el documento (certificado) que se intercambia manualmente",
        "nombre_manual": "Indique el nombre del documento (certificado) que intercambia manualmente",
        "dato_manual": "Indique el nombre del dato que intercambia manualmente (separados por coma)",
        "medio_interop": "Indique medio utilizado para interoperar electrónicamente",
        "institucion_proveedora": "Seleccione institución que provee el dato, documento (certificado) y/o expediente a través de la Red de Interoperabilidad del Estado",
        "servicio_web": "Seleccione el servicio web que consume a través de la Red de Interoperabilidad del Estado",
        "nombre_servicio_web": "Indique el nombre del servicio web consumido a través de Red de Interoperabilidad del Estado",
        "institucion_interopera": "Identifique la institución con la que interopera el dato, documento (certificado) y/o expediente",
        "nombre_set_de_datos": "Indique el nombre del dato o set de datos que interopera",
        "datos": "Dato, documentos(certificados) y/o expedientes en poder de otros órganos de la Administración del Estado",
        "id_procedimiento": "Id Procedimiento",
        "codigo_rnt": "Código RNT",
        "codigo_institucion": "Código institución",
        "nombre_institucion": "Nombre institución",
        "indice": "Indice",
        "region": "Región",
        "validado_autoridad": "Validado por la autoridad",
        "tipo_registro": "Tipo de registro",
    }

    __queries = {
        "query": __query,
        "nombre_hoja": "Otros Documentos",
        "orden": __orden,
        "columna_no_cosideradas": [],
        "forzar_texto": {},
        "ordenar": True,
        "renombrar": True,
    }

    def __init__(self, filters: Dict = None):
        self.id = filters["id"]
        self.perfil = filters["perfil"]
        self.institucion = filters["institutions"]
        self.year = filters["year"]

    def get_data(self) -> List[Dict]:
        data = self._get_data_from_db()
        # logger.info(f"----> Returning data for PS: {data}")
        return data

    def _get_data_from_db(self):
        data_df = []
        db = DbConnector()
        parametro = ["", "", ""]

        with db as con:
            data = con.execute(self.__query, (parametro,)).fetchall()

            data_df.append(
                {
                    "data": data,
                    "nombre_hoja": self.__queries["nombre_hoja"],
                    "orden": self.__queries["orden"],
                    "columna_no_cosideradas": self.__queries["columna_no_cosideradas"],
                    "ordenar": self.__queries["ordenar"],
                    "renombrar": self.__queries["renombrar"],
                    "forzar_texto": self.__queries["forzar_texto"],
                }
            )

        return data_df


class CPADDataProviderCustom(IDataProvider):
    __query = "select * from cpat.f_pagos(%s)"

    __orden = {
        "codigo_institucion": "Código de la institución",
        "nombre_institucion": "Nombre de la institución",
        "grupo_ltd": "Grupo LTD",
        "clasificacion_bid": "Clasificación LTD",
        "seguimiento_ltd": "Seguimiento LTD",
        "afecta_ltd": "Afecta a ley 21180",
        "region": "Región",
        "validado_autoridad": "Validado por Autoridad",
        "codigo_procedimiento": "Código del registro",
        "nombre_proceso_administrativo": "Nombre del registro",
        "tipo_registro": "Tipo de registro",
        "estado_procedimiento": "Estado",
        "pago_asociado": "Pago asociado",
        "tipo_moneda": "Tipo de moneda para realizar pago",
        "monto": "Monto",
        "id_procedimiento": "id_procedimiento",
        "codigo_rnt": "codigo_rnt",
    }

    __queries = {
        "query": __query,
        "nombre_hoja": "Pagos",
        "orden": __orden,
        "columna_no_cosideradas": [],
        "forzar_texto": {},
        "ordenar": True,
        "renombrar": True,
    }

    def __init__(self, filters: Dict = None):
        self.id = filters["id"]
        self.perfil = filters["perfil"]
        self.institucion = filters["institutions"]
        self.year = filters["year"]

    def get_data(self) -> List[Dict]:
        data = self._get_data_from_db()
        # logger.info(f"----> Returning data for PS: {data}")
        return data

    def _get_data_from_db(self):
        data_df = []
        db = DbConnector()
        parametro = ["", "", ""]

        with db as con:
            data = con.execute(self.__query, (parametro,)).fetchall()

            data_df.append(
                {
                    "data": data,
                    "nombre_hoja": self.__queries["nombre_hoja"],
                    "orden": self.__queries["orden"],
                    "columna_no_cosideradas": self.__queries["columna_no_cosideradas"],
                    "ordenar": self.__queries["ordenar"],
                    "renombrar": self.__queries["renombrar"],
                    "forzar_texto": self.__queries["forzar_texto"],
                }
            )

        return data_df


class INSTDataProviderCustom(IDataProvider):
    __query = "select * from cpat.instituciones order by id asc"

    __orden = {
        "id": "Identificador",
        "padre": "Identificador Padre",
        "codigo": "Código Institución",
        "descripcion": "Nombre de la institución",
        "tipo": "tipo",
        "sigla": "sigla",
        "fecha_inicio": "Fecha inicio gescode",
        "fecha_actualizacion": "Fecha actualización gescode",
        "cod_region": "Código región",
        "region": "Región",
        "indicador_transformacion_digital": "Indicador de transformacion digital",
        "ministerio_seguimiento": "Ministerio seguimiento",
        "clasificacion_bid": "Clasificación bid",
        "dr": "dr",
        "nivel": "nivel",
        "grupo_ltd": "Grupo ltd",
        "afecta_ltd": "Afecta ltd",
        "clasificacion_ltd": "Clasificación ltd",
        "seguimiento_ltd": "Seguimiento ltd",
        "afecta_ley_21180": "Afecta a ley 21180",
        "codigo_seguimiento": "Código seguimiento",
        "clasificacion_seguimiento": "Clasificación seguimiento",
        "tipologia_subdere": "Tipología subdere",
        "created_at": "Fecha creación Cpat",
        "updated_at": "Fecha actualización Cpat",
    }

    __queries = {
        "query": __query,
        "nombre_hoja": "Instituciones",
        "orden": __orden,
        "columna_no_cosideradas": [],
        "forzar_texto": {},
        "ordenar": True,
        "renombrar": True,
    }

    def __init__(self, filters: Dict = None):
        self.id = filters["id"]
        self.perfil = filters["perfil"]
        self.institucion = filters["institutions"]

    def get_data(self) -> List[Dict]:
        data_df = []
        db = DbConnector()

        with db as con:
            data = con.execute(
                self.__query,
            ).fetchall()

            data_df.append(
                {
                    "data": data,
                    "nombre_hoja": self.__queries["nombre_hoja"],
                    "orden": self.__queries["orden"],
                    "columna_no_cosideradas": self.__queries["columna_no_cosideradas"],
                    "ordenar": self.__queries["ordenar"],
                    "renombrar": self.__queries["renombrar"],
                    "forzar_texto": self.__queries["forzar_texto"],
                }
            )

        return data_df
