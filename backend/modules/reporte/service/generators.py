import openpyxl
from openpyxl.styles import Border, Side
from openpyxl import Workbook
from openpyxl.workbook.protection import WorkbookProtection
from io import BytesIO
import logging
import os
import zipfile
import pandas as pd
from abc import ABC, abstractmethod
from backend.modules.reporte.config.common import BaseConfig
from backend.modules.reporte.service.data_providers import DTIDataProvider, IDataProvider
from backend.modules.reporte.utils.helpers import (
    build_report_filepath,
    clean_temporary,
    get_current_year,
    ruta_archivo_zip,
)
from backend.modules.reporte.utils.queries import (
    get_dti_institutions,
    get_institutions_indicador_vigente,
    get_mes_anio_brecha_instituciones,
)
import uuid
from weasyprint import HTML
from weasyprint.urls import URLFetcher
from markupsafe import escape, Markup
from urllib.parse import urlparse, unquote

TMP_DIR = BaseConfig.TMP_DIR
TPT_DIR = BaseConfig.REPORTS_TEMPLATE_DIR

logger = logging.getLogger(__name__)

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
_XLSX_SAFE_OPTIONS = {"options": {"strings_to_formulas": False, "strings_to_urls": False}}


def _csv_safe_cell(value):
    """CSV no tiene tipo de celda: se antepone una comilla a lo que una planilla leería como fórmula."""
    if isinstance(value, str) and value.lstrip().startswith(_FORMULA_PREFIXES):
        return f"'{value}"
    return value


def _csv_safe_df(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    sanitized = df.copy()
    for col in sanitized.select_dtypes(include=["object", "string"]).columns:
        sanitized[col] = sanitized[col].map(_csv_safe_cell)
    return sanitized


def _celda_como_texto(celda) -> None:
    """openpyxl guarda como fórmula todo string que empieza con '='; se fuerza a texto, sin comilla visible.
    En xlsxwriter basta con _XLSX_SAFE_OPTIONS."""
    if celda.data_type == "f" and isinstance(celda.value, str):
        celda.data_type = "s"


class _ReporteURLFetcher(URLFetcher):
    """WeasyPrint incrusta <link/a rel=attachment href=file://...> y resuelve <img src> como file:// bajo base_url.
    Solo se permiten archivos dentro de la carpeta de plantillas (los logos cpat.png/sgd.png); allowed_protocols
    bloquea http/https/data, de modo que un dato inyectado no pueda leer archivos del contenedor ni hacer SSRF."""

    def __init__(self):
        super().__init__(allowed_protocols={"file"})

    def fetch(self, url, headers=None):
        destino = os.path.realpath(unquote(urlparse(url).path))
        permitido = os.path.realpath(TPT_DIR)
        if destino != permitido and not destino.startswith(permitido + os.sep):
            raise ValueError(f"Recurso fuera de la carpeta de plantillas bloqueado: {url}")
        return super().fetch(url, headers)


class IReportGenerator(ABC):
    """
    Abstract class for report generators.
    """

    @abstractmethod
    def generate_report(self, output_file: str, data_provider: IDataProvider):
        """
        Abstract method for generating a report.
        """
        # TODO: Implement clean_temporary()??


class CSVReportGenerator(IReportGenerator):
    """
    Concrete class for CSV Report.
    """

    # def generate_report(self, output_file: str, data_provider: IDataProvider):
    #     logger.info(f'Generating report file: {output_file}')

    #     provider_data = data_provider.get_data()
    #     logger.info(f'----> Obtained data from provider: {provider_data}')

    #     df = pd.DataFrame.from_dict(provider_data, orient='index')
    #     logger.info(f'Preparing DataFrame: {df}')

    #     df.to_csv(f'{TMP_DIR}/{output_file}', index=False)

    def generate_report(self, output_file: str, data_provider: IDataProvider):
        data_from_provider = data_provider.get_data()
        if isinstance(data_from_provider, list):
            # If data_provider is a list of dictionaries
            df = pd.DataFrame.from_dict(data_from_provider)
        elif isinstance(data_from_provider, dict):
            # If data_provider is a dictionary of dictionaries
            df = pd.DataFrame.from_dict(data_from_provider, orient="index")
        else:
            raise ValueError(
                f"Invalid data provider type: must be a list or a dictionary. Found: {type(data_provider)}."
            )
        _csv_safe_df(df).to_csv(f"{TMP_DIR}/{output_file}", index=False)


class XLSXReportGenerator(IReportGenerator):
    """
    Concrete class for XLSX Report.
    """

    # def generate_report(self, output_file: str, data_provider: IDataProvider):
    #     logger.info(f'Generating report: {output_file}')

    #     provider_data = data_provider.get_data()
    #     logger.info(f'----> Obtained data from provider: {provider_data}')

    #     df = pd.DataFrame.from_dict(provider_data, orient='index')
    #     logger.info(f'Preparing DataFrame: {df}')

    #     df.to_excel(f'{TMP_DIR}/{output_file}', index=False)

    def generate_report(self, output_file: str, data_provider: IDataProvider):
        data_from_provider = data_provider.get_data()
        if isinstance(data_from_provider, list):
            # If data_provider is a list of dictionaries
            df = pd.DataFrame.from_dict(data_from_provider)
        elif isinstance(data_from_provider, dict):
            # If data_provider is a dictionary of dictionaries
            df = pd.DataFrame.from_dict(data_from_provider, orient="index")
        else:
            raise ValueError(
                f"Invalid data provider type: must be a list or a dictionary. Found: {type(data_provider)}."
            )
        with pd.ExcelWriter(
            f"{TMP_DIR}/{output_file}", engine="xlsxwriter", engine_kwargs=_XLSX_SAFE_OPTIONS
        ) as writer:
            df.to_excel(writer, index=False)


class DTIReportGenerator(IReportGenerator):
    """
    Concrete class for DTI Report.
    """

    template = f"{BaseConfig.REPORTS_TEMPLATE_DIR}/dti.xlsx"

    def generate_report(self, output_file: str, data_provider: DTIDataProvider):
        """
        Used only for the DTI report.
        """
        records = data_provider.get_data()  # Data for all sheets
        sheets = data_provider.sheets  # No existe para 'CAPFDataProvider'
        workbook = openpyxl.load_workbook(self.template)
        # Summary sheet
        worksheet = workbook[sheets[0]]
        summary_data = records[0]
        for row, summary_value in zip(worksheet.iter_rows(min_row=2, max_col=2), summary_data):
            head_cell = row[0]
            data_cell = row[1]
            if head_cell.value:
                data_cell.value = summary_value
                _celda_como_texto(data_cell)

        if "Nomina" in workbook.sheetnames:
            nomina_sheet = workbook["Nomina"]
            workbook.remove(nomina_sheet)

        # Save the workbook with the first sheet
        file_path = f"{TMP_DIR}/{output_file}"
        workbook.save(file_path)
        workbook.close()

        # Payroll data
        payroll_data = records[1]
        # Convert payroll_data to DataFrame
        df = pd.DataFrame.from_dict(payroll_data, orient="index")

        with pd.ExcelWriter(file_path, engine="openpyxl", mode="a") as writer:
            df.to_excel(writer, sheet_name=sheets[1], index=False)
            for row in writer.sheets[sheets[1]].iter_rows():
                for celda in row:
                    _celda_como_texto(celda)


class ZIPReportGenerator(IReportGenerator):
    """
    Concrete class for ZIP Report.
    """

    def generate_report(self, output_file: str, data_provider: DTIDataProvider):
        internal_generator = DTIReportGenerator()
        with zipfile.ZipFile(f"{TMP_DIR}/{output_file}", "x") as archive:
            for institution in get_dti_institutions():
                # logger.info(f'Generating report for institution ID: {institution.get("ID")}')
                dti_filename = build_report_filepath(filename=institution.get("NAME", "No encontrado"), fmt="xlsx")
                data_provider.filters = {"oae": institution.get("ID", 717)}
                internal_generator.generate_report(output_file=dti_filename, data_provider=data_provider)
                archive.write(f"{TMP_DIR}/{dti_filename}", arcname=dti_filename)
                clean_temporary(dti_filename)


"""
GENERADORES CUSTOM PARA LOS REPORTES
"""


class XLSXCustom(IReportGenerator):
    def generate_report(self, output_file: str, data_provider: IDataProvider):
        writer = getattr(data_provider, "write_report_file", None)
        if callable(writer):
            writer(f"{TMP_DIR}/{output_file}", "xlsx")
            return
        data = data_provider.get_data()
        with pd.ExcelWriter(
            f"{TMP_DIR}/{output_file}", engine="xlsxwriter", engine_kwargs=_XLSX_SAFE_OPTIONS
        ) as writer:
            for item in data:
                df = pd.DataFrame(item["data"])

                if df.empty:
                    df = pd.DataFrame(columns=item["orden"].keys())

                if item["orden"] is not None:
                    if item["ordenar"] is True:
                        df = df[item["orden"].keys()]
                    if item["renombrar"] is True:
                        df = df.rename(columns=item["orden"])

                columnas_a_borrar = [col for col in item["columna_no_cosideradas"] if col in df.columns]
                if columnas_a_borrar:
                    df = df.drop(columns=columnas_a_borrar)

                header = item.get("header", True)

                if item.get("filas_no_consideradas", []):
                    filas_a_borrar = [fila for fila in item["filas_no_consideradas"] if fila in df.index]
                    if filas_a_borrar:
                        df = df.drop(filas_a_borrar, axis=0)

                df.to_excel(writer, item["nombre_hoja"], index=False, header=header)
                worksheet = writer.sheets[item["nombre_hoja"]]
                width = item.get("estilo_width", 30)
                worksheet.set_column(0, df.shape[1] - 1, width=width, cell_format=None)

                for columna in item.get("estilo_width_columna", []):
                    width_columna = columna.get("columna_width")
                    id_columna = columna.get("id_columna")
                    cell_format = {}
                    if columna.get("text_align", None):
                        cell_format["align"] = columna.get("text_align")
                    if columna.get("text_valign", None):
                        cell_format["valign"] = columna.get("text_valign")
                    # align = columna.get("text_align", None)
                    # valign = columna.get("text_valign", None)
                    cell_format = writer.book.add_format(cell_format) if cell_format is not None else None
                    worksheet.set_column(id_columna, id_columna, width=width_columna, cell_format=cell_format)

                for celda in item.get("estilo_celdas_combinadas", []):
                    if celda["id_nombre_celda"] is None:
                        if not celda.get("indices", None) is None:
                            indices = celda["indices"].split(",")
                            texto = df.iloc[int(indices[0]), int(indices[1])]
                        else:
                            texto = None
                    else:
                        texto = df.columns[celda["id_nombre_celda"]]
                    estilo_celda = writer.book.add_format(celda["estilo"])
                    # worksheet.merge_range(celda["celda"], df.columns[celda["id_nombre_celda"]], estilo_celda)
                    worksheet.merge_range(celda["celda"], texto, estilo_celda)

                for fondo in item.get("estilo_por_rango_celdas", []):
                    rango_celdas = fondo["rango"]
                    estilos = writer.book.add_format(fondo["estilo"])
                    worksheet.conditional_format(rango_celdas, {"type": "no_errors", "format": estilos})

                for fila in item.get("estilo_fila", []):
                    estilo_fila = writer.book.add_format(fila["estilo"])
                    worksheet.set_row(fila["fila"], None, estilo_fila)

        if data is None or not data:
            protegido = False
        else:
            protegido = data[0].get("protegido", False)

        if protegido:
            # bloque para quitar bordes y aplicar proteccion al excel
            workbook = openpyxl.load_workbook(f"{TMP_DIR}/{output_file}")
            no_bordes = Border(
                left=Side(border_style=None),
                right=Side(border_style=None),
                top=Side(border_style=None),
                bottom=Side(border_style=None),
            )

            for nombre_hoja in workbook.sheetnames:
                worksheet = workbook[nombre_hoja]
                for celda in worksheet[1]:
                    celda.border = no_bordes
                if data[0].get("protegido", False):
                    worksheet.protection.sheet = True
                    # worksheet.protection.set_password('ITD2024')
                    worksheet.protection.set_password("STD2025")
            workbook.save(f"{TMP_DIR}/{output_file}")


class CSVCustom(IReportGenerator):
    def generate_report(self, output_file: str, data_provider: IDataProvider):
        writer = getattr(data_provider, "write_report_file", None)
        if callable(writer):
            writer(f"{TMP_DIR}/{output_file}", "csv")
            return
        data = data_provider.get_data()
        dfs = []
        for item in data:
            df = pd.DataFrame(item["data"])
            if df.empty:
                df = pd.DataFrame(columns=item["orden"].keys())

            if item["orden"] is not None:
                if item["ordenar"] is True:
                    df = df[item["orden"].keys()]
                if item["renombrar"] is True:
                    df = df.rename(columns=item["orden"])

            columnas_a_borrar = [col for col in item["columna_no_cosideradas"] if col in df.columns]
            if columnas_a_borrar:
                df = df.drop(columns=columnas_a_borrar)
            dfs.append(df)

        df_combinado = pd.concat(dfs, axis=0)
        _csv_safe_df(df_combinado).to_csv(f"{TMP_DIR}/{output_file}", index=False, encoding="utf-8")


class ZIPCustom(IReportGenerator):
    def generate_report(self, output_file: str, data_provider: IDataProvider):
        """para generacion de consolidado de archivos en formato zip"""

        with zipfile.ZipFile(f"{TMP_DIR}/{output_file}", "x") as archive:
            indice = 0
            for institution in get_institutions_indicador_vigente():
                indice += 1
                fmt = "xlsx"
                uuid_str = str(uuid.uuid4())

                if data_provider.provider == "CBDataProviderCustom":
                    codigo_seguimiento = (institution.get("CODIGO") or f"XX-XXX-XXXXX{indice}").replace("-", "")
                    fecha = get_mes_anio_brecha_instituciones(data_provider.periodo, data_provider.institucion)
                    data_provider.institucion = institution.get("ID")
                    nombre_archivo = f"{codigo_seguimiento}_DIAGNOSTICO_CPAT_{fecha}_{uuid_str[0:8]}"
                    fmt = "pdf"
                    generador_archivo = PDFCustom()
                elif data_provider.provider == "CAPFDataProviderCustom":
                    codigo_seguimiento = (institution.get("CODIGO") or f"XXXXX{indice}").replace("-", "")
                    data_provider.perfil = "0"
                    data_provider.id = institution.get("ID")
                    nombre_archivo = f"{codigo_seguimiento}_CONSOLIDADO_CPAT_{uuid_str[0:8]}"
                    generador_archivo = XLSXCustom()

                ruta_filename = ruta_archivo_zip(nombre_archivo, fmt=fmt)
                generador_archivo.generate_report(output_file=ruta_filename, data_provider=data_provider)
                archive.write(f"{TMP_DIR}/{ruta_filename}", arcname=ruta_filename)
                clean_temporary(ruta_filename)


class PDFCustom(IReportGenerator):
    def generate_report(self, output_file: str, data_provider: IDataProvider):
        dataprovider = data_provider.get_data()
        with open(f"{TMP_DIR}/{output_file}", "wb") as pdf:
            if dataprovider:
                data = dataprovider[0]["data"]
            url_base_img = f"{TPT_DIR}/"
            template = PDFCustom.get_pdf_template()
            html_content = PDFCustom.update_template(template, data)
            HTML(string=html_content, base_url=url_base_img, url_fetcher=_ReporteURLFetcher()).write_pdf(target=pdf)

    @staticmethod
    def get_pdf_template():
        template = """
            <!DOCTYPE html>
                <html lang="es">
                <head>
                <meta charset="UTF-8">
                <title>Tablas HTML</title>
                <style>
                    body {
                        font-family: sans-serif;
                        margin: 5px;
                    }

                    /* CONFIGURACIÓN DE PÁGINA */
                    @page {
                        size: A4;
                    }

                    /* Tu configuración horizontal con márgenes de hoja reducidos */
                    @page horizontal_section {
                        size: A4 landscape;
                        margin-top: 1.0cm;  /* Reducido al mínimo para ganar espacio en el cuerpo */
                        margin-bottom: 1.0cm;
                        margin-left: 1.0cm;
                        margin-right: 1.0cm;
                    }

                    /* EL NUEVO DIV CABECERA:
                       Al estar en el cuerpo del HTML, WeasyPrint lo pinta primero de forma nativa
                    */
                    .cabecera-bloque {
                        display: flex !important;
                        display: -webkit-box !important; /* Compatibilidad para versiones antiguas de WeasyPrint */
                        justify-content: space-between !important; /* Envía uno a la izquierda y otro a la derecha */
                        align-items: center !important;    /* Los alinea verticalmente al centro */
                        width: 100% !important;
                        margin-bottom: 20px !important;    /* Despega la cabecera de la tabla */
                    }

                    /* Estilo para el logo izquierdo (Gobierno) */
                    .cabecera-bloque .logo-izq {
                        height: 40px !important;
                        width: auto !important;
                    }

                    /* Estilo para el logo derecho (Tu nueva imagen) */
                    .cabecera-bloque .logo-der {
                        height: 40px !important; /* Puedes ajustar el alto que quieras para este logo */
                        width: auto !important;
                    }

                    /* Clase contenedora horizontal: apila todo de arriba hacia abajo */
                    .pagina-horizontal {
                        page: horizontal_section;
                        break-before: page;
                        display: block !important;
                        width: 100%;
                    }

                    /* Estilos generales para ambas tablas al 100% de ancho */
                    table {
                        border-collapse: collapse;
                        margin-bottom: 25px;
                        width: 100% !important;
                    }

                    th, td {
                        border: 1px solid #000;
                        padding: 8px 12px;
                        text-align: left;
                        vertical-align: middle;
                    }

                    /* Tu clase existente configurada como bloque al 100% */
                    .tabla-izquierda {
                        width: 100% !important;
                        margin-bottom: 25px !important;
                        display: transparent; /* Permite que la tabla interna maneje el flujo */
                    }

                    /* Forzamos a la tabla a comportarse como una tabla de bloque al 100% del ancho de la hoja */
                    .tabla-izquierda table {
                        display: table !important;
                        width: 100% !important;
                        max-width: 100% !important;
                        table-layout: auto; /* Cambiamos a auto para que WeasyPrint estire las celdas de margen a margen */
                    }

                    /* Estilos específicos para la segunda tabla con fondo azul claro */
                    .tabla-azul {
                        background-color: #e6f2ff;
                        width: 100% !important;
                    }

                    .tabla-azul th {
                        background-color: #b3d7ff;
                    }

                    .fila-expandida {
                        background-color: #f0f0f0;
                        font-weight: bold;
                    }

                    th {
                        font-size: 10px;
                    }
                    td {
                        font-size: 9px;
                    }

                    .clear {
                        display: block;
                        clear: both;
                    }
                </style>
            </head>
            <body>

            <div class="pagina-horizontal">
                <div class="cabecera-bloque">
                    <img class="logo-izq" src="cpat.png" alt="">
                    <img class="logo-der" src="sgd.png" alt="">
                </div>

                <table class="tabla-izquierda">
                    <thead>
                        <tr class="fila-expandida">
                            <th colspan="2">Información Institucional</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td>Órgano de la administración del Estado (OAE)</td>
                            <td>{{td1}}</td>
                        </tr>
                        <tr>
                            <td>Coordinador/a de Transformación Digital</td>
                            <td>{{td2}}</td>
                        </tr>
                        <tr>
                            <td>Fecha Cierre</td>
                            <td>{{td3}}</td>
                        </tr>
                        <tr>
                            <td>Total de procedimientos administrativos de función específica</td>
                            <td>{{td4}}</td>
                        </tr>
                        <tr>
                            <td>Total de procedimientos administrativos de función específica con tipo de usuario
                            persona natural y jurídica (se excluyen los procedimientos administrativos dirigidos
                            exclusivamente a órganos de la administración del Estado)</td>
                            <td>{{td5}}</td>
                        </tr>
                    </tbody>
                </table>
                <div></div>

                <table class="tabla-azul">
                    <thead>
                        <tr>
                            <th>Estándar requerido para el procedimiento administrativo de función específica</th>
                            <th>Cumple</th>
                            <th>Total</th>
                            <th>Porcentaje de cumplimiento del estándar</th>
                            <th>Descripción del cálculo de cumplimiento del estándar</th>
                        </tr>
                    </thead>
                    <tbody>
                        {{tr1}}
                        {{tr2}}
                        {{tr3}}
                        {{tr4}}
                        {{tr5}}
                    </tbody>
                </table>
            </div>

            <!-- Div para evitar problemas de diseño con el float de la primera tabla -->
            <div class="clear"></div>

        </body>
        </html>"""
        return template

    @staticmethod
    def update_template(template, data):

        if not data is None:
            # str(escape(...)): el nombre del CTD y la OAE son texto editable; se escapan para que no inyecten HTML
            template = template.replace("{{td1}}", str(escape(data.get("gen_oae", ""))))
            template = template.replace("{{td2}}", str(escape(data.get("gen_ctd", ""))))
            template = template.replace("{{td3}}", str(escape(data.get("gen_fecha_cierre", ""))))
            template = template.replace("{{td4}}", str(escape(data.get("gen_total_registros_fe_con_oae", ""))))
            template = template.replace("{{td5}}", str(escape(data.get("gen_total_registros_fe_sin_oae", ""))))

            template = template.replace(
                "{{tr1}}",
                PDFCustom.formatea_fila_rpt(
                    data.get("fe_auth_cu_ct_estandar", ""),
                    data.get("fe_auth_cu_ct_cumple", ""),
                    data.get("fe_auth_cu_ct_total", ""),
                    data.get("fe_auth_cu_ct_brecha_porcentaje", ""),
                    Markup(data.get("auth_cu_ct_des_calculo", "")),
                ),
            )

            template = template.replace(
                "{{tr2}}",
                PDFCustom.formatea_fila_rpt(
                    data.get("fe_interop_estandar", ""),
                    data.get("fe_interop_cumple", ""),
                    data.get("fe_interop_total", ""),
                    data.get("fe_interop_brecha_porcentaje", ""),
                    Markup(data.get("interop_des_calculo", "")),
                ),
            )

            template = template.replace(
                "{{tr3}}",
                PDFCustom.formatea_fila_rpt(
                    data.get("fe_notif_electr_estandar", ""),
                    data.get("fe_notif_electr_cumple", ""),
                    data.get("fe_notif_electr_total", ""),
                    data.get("fe_notif_electr_brecha_porcentaje", ""),
                    Markup(data.get("notif_electr_des_calculo", "")),
                ),
            )
            """
            template = template.replace("{{tr4}}",
                                        PDFCustom.formatea_fila_rpt(data.get("fe_plataf_electr_ini_sol_estandar",""),
                                                                    data.get("fe_plataf_electr_ini_sol_cumple",""),
                                                                    data.get("fe_plataf_electr_ini_sol_total",""),
                                                                    data.get("fe_plataf_electr_ini_sol_brecha_porcentaje",""),
                                                                    Markup(data.get("plataf_electr_ini_sol_des_calculo",""))))
            """
            template = template.replace(
                "{{tr4}}",
                PDFCustom.formatea_fila_rpt(
                    data.get("fe_exp_electr_accs_int_estandar", ""),
                    data.get("fe_exp_electr_accs_int_cumple", ""),
                    data.get("fe_exp_electr_accs_int_total", ""),
                    data.get("fe_exp_electr_accs_int_brecha_porcentaje", ""),
                    Markup(data.get("exp_electr_accs_int_des_calculo", "")),
                ),
            )

            template = template.replace(
                "{{tr5}}",
                PDFCustom.formatea_fila_rpt(
                    data.get("fe_env_electr_coms_oae_estandar", ""),
                    data.get("fe_env_electr_coms_oae_cumple", ""),
                    data.get("fe_env_electr_coms_oae_total", ""),
                    data.get("fe_env_electr_coms_oae_brecha_porcentaje", ""),
                    Markup(data.get("env_electr_coms_oae_des_calculo", "")),
                ),
            )
        else:
            template = template.replace("{{td1}}", "")
            template = template.replace("{{td2}}", "")
            template = template.replace("{{td3}}", "")
            template = template.replace("{{td4}}", "")
            template = template.replace("{{td5}}", "")
            template = template.replace("{{tr1}}", "<tr><td></td><td></td><td></td><td></td><td></td></tr>")
            template = template.replace("{{tr2}}", "<tr><td></td><td></td><td></td><td></td><td></td></tr>")
            template = template.replace("{{tr3}}", "<tr><td></td><td></td><td></td><td></td><td></td></tr>")
            template = template.replace("{{tr4}}", "<tr><td></td><td></td><td></td><td></td><td></td></tr>")
            template = template.replace("{{tr5}}", "<tr><td></td><td></td><td></td><td></td><td></td></tr>")
            template = template.replace("{{tr6}}", "<tr><td></td><td></td><td></td><td></td><td></td></tr>")
        return template

    def formatea_fila_rpt(*args):
        # escape() neutraliza cualquier HTML del dato; los valores ya envueltos en Markup (des_calculo,
        # formato <b>/<p>/<br> del catálogo) pasan intactos.
        template = "<tr>"
        for arg in args:
            template += f"<td>{escape(arg)}</td>"
        template += "</tr>"
        return template
