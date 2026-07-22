import os
import base64
import logging
from io import BytesIO
from config.db import db
from flask import jsonify
from sqlalchemy import text
from weasyprint import HTML
from datetime import datetime
from models import OaeModel, OaeObjetiveModel, PeriodPlanModel
from helpers.utils import f_prioritized_subdimensions, f_score_subdimensions, get_dimensions

class DOWNLOAD_PLAN:
    def __init__(self):
        self.logo_path = "images/logo.png"

    def get_html_template(self, body_html, is_draft):
        watermark_html = ""
        if is_draft:
            watermark_html = '<div class="watermark">Documento borrador</div>'
        return f"""
        <!DOCTYPE html>
        <html lang="es">
        <head>
            <meta charset="UTF-8">
            <style>
                @page {{
                    size: A4;
                    margin-top: 3.5cm;  
                    margin-right: 2cm;
                    margin-bottom: 2cm;
                    margin-left: 2cm;
                    @top-right {{
                        content: element(header);
                    }}
                    @bottom-right {{
                        content: counter(page);
                        font-size: 10pt;
                        color: #555;
                        padding-right: 1cm;
                    }}
                }}
                body {{
                    font-family: Arial, sans-serif;
                    font-size: 11pt;
                    line-height: 1.4;
                    text-align: justify;
                    margin: 0;
                }}    
                .header {{
                    position: running(header);
                    text-align: right;
                    padding-top: 0.5cm;
                    padding-right: 0cm;
                }}
                .header img {{
                    width: 102.4mm;
                    height: 16.7mm;
                }}    
                .watermark {{
                    position: fixed;
                    top: 55%;
                    left: 50%;
                    transform: translate(-50%, -50%) rotate(-45deg);
                    font-size: 90px;
                    color: rgba(150, 150, 150, 0.15);
                    white-space: nowrap;
                    text-align: center;
                    z-index: 0;
                    pointer-events: none;
                }}
                .title {{
                    text-align: center;
                    font-weight: bold;
                    font-size: 14pt;
                    margin: 0;
                    line-height: 1.2;
                }}
                ul {{
                    margin: 5px 0 0 20px;
                    padding: 0;
                }}
                table {{
                    width: 100%;
                    border-collapse: collapse;
                    page-break-inside: auto;
                }}
                tr, td {{
                    page-break-inside: auto;
                    break-inside: avoid;
                }}
                .alpha-list {{
                    list-style-type: lower-alpha;
                    padding-left: 10mm;
                    margin-top: 0;
                    margin-bottom: 0;
                }}
                .alpha-list li {{
                    margin: 3;
                    padding: 0;
                }}
                .alpha-list li p {{
                    margin: 0;
                }}
                .subpoints {{
                    list-style-type: none;
                    margin-top: 5px;
                    margin-bottom: 0;
                    margin-left: 5;
                }}
                .subpoints li {{
                    margin: 0;
                    padding: 0;
                    position: relative;
                }}
                .subpoints li::before {{
                    content: '• ';
                    color: black;
                    font-size: 2.5em;
                    position: absolute;
                    left: -6mm;
                    top: -0.20em;
                    line-height: 1;
                }}
                .footer {{
                    text-align: center;
                    margin-top: 15mm;
                }}
                .subdimension-table {{
                    width: 100%;
                }}
                .subdimension-table thead {{
                    display: table-row-group;
                }}
                .subdimension-table th,
                .subdimension-table td {{
                    border: 1px solid black;
                    padding: 8px;
                }}
                .subdimension-table th {{
                    text-align: center;
                    font-weight: bold;
                }}
                .subdimension-table td {{
                    text-align: left;
                }}
                table.initiative-table {{
                    width: 100%;
                    font-family: Arial, sans-serif;
                }}
                table.initiative-table td, table.initiative-table th {{
                    border: 1px solid black;
                    padding: 6px 10px;
                    vertical-align: top;
                }}
                table.initiative-table-years td, table.initiative-table-years th {{
                    border: 1px solid black;
                    padding: 6px 10px;
                    text-align: center;
                }}
                table.initiative-table-years tr {{
                    text-align: left;
                }}
            </style>
        </head>
        <body>
            <div class="header">
                <img src="{self.logo_path}" alt="Logo">
            </div>    
            {watermark_html}    
            {body_html}
        </body>
        </html>
        """


    def generate_prioritized_subdimensions_pdf(self, oae_id, period_id, is_draft, is_ld=False):
        try:
            data    = f_prioritized_subdimensions(oae_id)
            sent_at = self.get_sent_at(oae_id)
            initiatives_summary = self.get_oae_activity_summary(oae_id)
            score_subdimension, status_code = f_score_subdimensions(oae_id)
            score_subdimension = score_subdimension.get_json()
            current_index     = 0
            total_initiatives = sum(
                len(sub.get("initiatives", []))
                for dim in data
                for sub in dim.get("subdimensions", [])
            )
            institution = self.get_name_oae(oae_id)
            complementary_objetive = self.get_objetive_by_oae(oae_id)
            page1 = f'''
            <div class="title">Sistema de Transformación Digital (PMG-MEI 2025)</div>
            <div class="title">Plan de Transformación Digital</div><br>
            <div>
                <p>
                    De acuerdo a lo establecido en el Decreto Exento Nº 432 del Ministerio de Hacienda, en
                    particular en el requisito técnico 1 de la Etapa 2 “La institución elabora un plan de
                    transformación digital que aborde las brechas del diagnóstico prioritarias en materia de
                    procedimientos administrativos y otras tramitaciones electrónicas, calidad web, gestión
                    de datos, incorporando el enfoque integrado de gobierno basado en la integración de
                    servicios, según los lineamientos de la Secretaría de Gobierno Digital. El plan deberá
                    contar con la opinión técnica favorable de la Red de Expertos(as) en términos de
                    completitud y coherencia, y ser aprobado por la jefatura de servicio mediante resolución”.
                </p>
                <p style="margin-bottom: 0;"> 
                    En complemento, el requisito técnico 2 de la Etapa 2 establece que “El plan de
                    transformación digital se diseñará con un horizonte de trabajo de al menos 3 años, el que
                    deberá actualizarse si corresponde y considerará al menos los siguientes contenidos:
                </p>            
                <ol class="alpha-list">
                    <li>
                        <p>Objetivo general.</p>
                    </li>
                    <li>
                        <p>Descripción de las principales brechas prioritarias detectadas en el diagnóstico.</p>
                    </li>
                    <li>
                        <p>Iniciativas de transformación digital, alineadas con el proceso de Evaluación de Proyectos de Tecnologías de la Información (Evaltic), que detallan al menos los siguientes contenidos:</p>
    
                        <ul class="subpoints">
                            <li>Objetivo.</li>
                            <li>Área responsable de la iniciativa.</li>
                            <li>Estimación de costo de cada iniciativa, recursos, bienes y servicios necesarios para su implementación.</li>
                            <li>Cronograma de actividades, hitos e indicadores que permitan evaluar el avance de la iniciativa.</li>
                        </ul>
                    </li>
                </ol>
            </div>
            <div>'''
            if sent_at:
                page1+=f'''<p>En este contexto, la institución {institution} informa su plan de transformación
                digital a la Secretaría de Gobierno Digital del Ministerio de Hacienda, con fecha {sent_at},
                a través de la plataforma de reporte <a href="https://std.digital.gob.cl/">https://std.digital.gob.cl/.</a></p>'''

            page1+=f'''
                <p>Se deja constancia que el presente documento debe ser aprobado por la Jefatura de
                servicio mediante resolución, dentro del periodo de medición 2025.</p>
            </div>
    
            <div class="footer">
                Atentamente,<br/>
                Red de Gobierno Digital
            </div></div>
            <div style="page-break-after: always;"></div>
            '''
            page2 = f'''
                <p style="margin-bottom: 0; font-size: 12pt; display: flex;margin-left: 2em"> 
                    <b style="flex-shrink: 0; padding-right: 5px;">a.</b>
                    <span style="font-weight: bold; flex-grow: 1;">
                        Objetivo general del plan de transformación digital
                    </span>
                </p>
                <p style="margin-top: 0"> 
                    El <b>objetivo general</b> de este plan de transformación digital es “Instalar progresivamente los
                    principios y estándares de gobierno digital en la gestión de las instituciones, para mejorar la
                    calidad de los servicios entregados a las personas”.
                </p>'''

            if complementary_objetive:
                page2+=f'''<p>Como objetivo complementario, la institución agrega "{complementary_objetive}".</p>'''

            page2+=f'''
            <p style="margin-bottom: 0; font-size: 12pt; display: flex;margin-left: 2em"> 
                <b style="flex-shrink: 0; padding-right: 5px;">b.</b>
                <span style="font-weight: bold; flex-grow: 1; text-align: justify;">
                    Descripción de las principales brechas prioritarias detectadas en el diagnóstico
                </span>
            </p>

            <p style="margin-top: 0;"> 
                Los resultados obtenidos durante el diagnóstico institucional en materia de transformación digital
                se indican en la tabla a continuación, desglosados por dimensión (soporte electrónico, calidad web
                y gestión de datos) y subdimensión (58).
            </p>
            <p>Este diagnóstico tiene fecha de corte 30 de junio de 2025 y para estos efectos, cualquier resultado
            distinto de 100% se considera una brecha en la subdimensión evaluada. El detalle de estos
            resultados puede ser consultado en la plataforma de reporte del Sistema de Transformación
            Digital <a href="https://std.digital.gob.cl/">std.digital.gob.cl</a>.
            </p>'''
            dimensions = get_dimensions(oae_id)
            current_dim_index = 0
            all_dimension_tables = ""
            for dim_name in dimensions.keys():
                mapping_data = dimensions.get(dim_name, {})
                description_text = mapping_data.get("description")
                dimension_data_ordered = self.extract_and_order_table_data(
                    score_subdimension,
                    mapping_data["dimension_name"],
                    mapping_data["instrument_label"]
                )
                rows_html = ""
                index=0
                if dimension_data_ordered:
                    current_dim_index += 1
                    for name, details in dimension_data_ordered.items():
                        index+=1
                        rows_html += f'''
                            <tr>
                                <td>{index}. {name}</td>
                                <td style="text-align: center;">{details["percentage"]}</td>
                                <td style="text-align: center;">{details["prioritized"]}</td>
                            </tr>'''
                    dimension_html = f'''
                        <div style="line-height: 1.4;">
                            <div style="text-indent: 2em">
                                {current_dim_index}. <b>Dimensión {dim_name}:</b>
                            </div>
                        
                    <p style="margin-top: 0;margin-bottom: 15px;padding-left: 3em;text-indent: 0;">{description_text}</p></div>
                    <table class="subdimension-table" style="margin-top: 5mm;">
                        <thead>
                            <tr>
                                <th>Subdimensión</th>
                                <th>Resultado</th>
                                <th>Brecha priorizada</th>
                            </tr>
                        </thead>
                        <tbody>
                            {rows_html}
                        </tbody>
                    </table><br>
                        '''
                    all_dimension_tables += dimension_html
            page3=f'''
            <p style="margin-bottom: 0; font-size: 12pt; display: flex;margin-left: 2em"> 
                <b style="flex-shrink: 0; padding-right: 5px;">c.</b>
                    <span style="font-weight: bold; flex-grow: 1;">
                        Iniciativas de transformación digital
                    </span>
            </p>
            <p style="margin-top: 0;margin-bottom: 0"> 
                Este plan de transformación digital se encuentra compuesto de un total de {total_initiatives} de
                iniciativas, detalladas en las páginas a continuación.
            </p><br>'''

            if initiatives_summary: page3+=self.get_table_for_years(initiatives_summary)
            page3+=f'''
            <p>Por cada iniciativa, se detallan los contenidos
                mínimos establecidos en el requisito técnico 2 de la Etapa 2 del Sistema de Transformación Digital,
                es decir:
            </p>
                <ul class="subpoints" style="margin-left: 50px;margin-top: 0">
                    <li>Objetivo</li>
                    <li>Área responsable de la iniciativa</li>
                    <li>Estimación de costo de cada iniciativa, recursos, bienes y servicios necesarios para su implementación</li>
                    <li>Cronograma de actividades, hitos e indicadores que permitan evaluar el avance de la iniciativa</li>
                </ul><br>
            '''
            all_initiatives = ""
            for dimension in data:
                dim_name = dimension.get("dimension")
                for subdimension in dimension.get("subdimensions", []):
                    subdimension_name = subdimension.get("subdimension_name", "")
                    for initiative in subdimension.get("initiatives", []):
                        current_index += 1
                        all_initiatives+= f"""
                        <table class="initiative-table">
                            <tr>
                                <td>Dimensión</td>
                                <td>{dim_name}</td>
                            </tr>
                            <tr>
                                <td>Subdimensión</td>
                                <td>{subdimension_name}</td>
                            </tr>
                            <tr>
                                <td>Nombre iniciativa</td>
                                <td>
                                    {initiative.get("initiative_code")}</b> | {initiative.get("initiative")}
                                </td>
                            </tr>
                            <tr>
                                <td>Brecha</td>
                                <td>{initiative.get("gap") or ""}</td>
                            </tr>
                            <tr>
                                <td>Objetivo específico</td>
                                <td>{initiative.get("objetive") or ""}</td>
                            </tr>
                            <tr>
                                <td>Indicador de procesos</td>
                                <td>{initiative.get("process_indicator") or ""}</td>
                            </tr>
                            <tr>
                                <td>Indicador de resultados</td>
                                <td>{initiative.get("impact_indicator") or ""}</td>
                            </tr>
                            <tr>
                                <td>Área responsable</td>
                                <td>{initiative.get("responsible_area") or ""}</td>
                            </tr>
                            <tr>
                                <td>Costo aproximado</td>
                                <td>{initiative.get("cost") or ""}</td>
                            </tr>
                            <tr>
                                <td>Código de Evaltic (opcional)</td>
                                <td>{initiative.get("evaltic_code") or ""}</td>
                            </tr>
                            <tr>
                                <td>Observaciones (opcional)</td>
                                <td>{initiative.get("observation") or ""}</td>
                            </tr>
                        </table><br>
                        """
                        for milestone in initiative.get("milestones", []):
                            milestone_text = milestone.get("milestone", "")
                            milestone_date = self.format_date(milestone.get("end_date"))
                            all_initiatives += f"""
                                <table class="initiative-table">
                                    <tr>
                                        <td colspan="3">Cronograma de actividades e hitos</td>
                                    </tr>
                                    <tr>
                                        <td>Actividades</td>
                                        <td>Fecha de inicio</td>
                                        <td>Fecha de término</td>
                                    </tr>
                                """
                            for activity in milestone.get("activities", []):
                                all_initiatives += f"""
                                    <tr>
                                        <td>{activity.get("activity")}</td>
                                        <td style="text-align: center;">{self.format_date(activity.get("start_date"))}</td>
                                        <td style="text-align: center;">{self.format_date(activity.get("end_date"))}</td>
                                    </tr>
                                    """
                            all_initiatives+=f"""<tr>
                                                    <td> Hito: {milestone_text}</td>
                                                    <td colspan="2" style="text-align: center;">{milestone_date}</td>
                                                </tr>
                                            </table><br>"""
            all_body_html = page1 + page2 + all_dimension_tables + page3 + all_initiatives
            html_content = self.get_html_template(all_body_html, is_draft)
            return self.download_pdf(html_content, self.get_filename(oae_id), is_ld)
        except Exception as e:
            logging.error("An error occurred while creating the prioritized subdimensions PDF: %s", e)


    def download_pdf(self, html_content, filename, is_ld):
        for name in ['weasyprint', 'cairocffi', 'cairocffi.*', 'fontTools', 'fontTools.*']:
            logging.getLogger(name).setLevel(logging.CRITICAL)
            logging.getLogger(name).propagate = False
        pdf_buffer = BytesIO()
        HTML(string=html_content, base_url=".").write_pdf(pdf_buffer)
        if is_ld:
            namefile = os.path.join('oae_plan_auto_generation', filename)
            HTML(string=html_content, base_url=".").write_pdf(namefile)
        pdf_bytes   = pdf_buffer.getvalue()
        encoded_pdf = base64.b64encode(pdf_bytes).decode('utf-8')
        return jsonify({
            "filename": filename,
            "pdf_base64": encoded_pdf
        })


    def get_sent_at(self, oae_id):
        try:
            period_plan = (
                db.session.query(PeriodPlanModel)
                .filter(PeriodPlanModel.oae_id == oae_id)
                .filter(PeriodPlanModel.sent_at.isnot(None))
                .order_by(PeriodPlanModel.sent_at.desc())
                .first()
                )
            if period_plan.sent_at:
                return period_plan.sent_at.strftime("%d-%m-%Y %H:%M")
            else: return None
        except Exception as e:
            return ""


    def get_table_for_years(self, initiatives_summary):
        all_years = set()
        for category_data in initiatives_summary.values():
            all_years.update(category_data.keys())
        years_to_show = sorted(list(all_years))
        row_mapping = {
            'activities': 'Total actividades',
            'milestone': 'Total hitos',
            'initiatives': 'Total iniciativas',
        }
        header_cells = "".join([f"<td>{year}</td>" for year in years_to_show])
        table_header = f"""
            <tr>
                <td></td>
                {header_cells}
                <td>Total</td>
            </tr>
        """
        table_body = ""
        for type_reg, display_name in row_mapping.items():
            data_cells = ""
            category_data = initiatives_summary.get(type_reg, {})
            for year in years_to_show:
                count = category_data.get(year, '')
                data_cells += f'<td style="text-align: center;">{count}</td>'
            total = sum(category_data.values())
            table_body += f"""
            <tr>
                <td style="text-align: left;">{display_name}</td>
                {data_cells}
                <td style="text-align: center;">{total}</td>
            </tr>
        """
        table_html = f"""
        <table class="initiative-table-years">
            {table_header}
            {table_body}
        </table>
        <br>"""
        return table_html

    def get_name_oae(self, oae_id):
        oae     = db.session.query(OaeModel).filter(OaeModel.id == oae_id).first()
        return oae.descripcion

    def get_oae_activity_summary(self, oae_id):
        try:
            result = db.session.execute(
                text("SELECT * FROM plan.f_resume_plan(:oae_id)"),
                {"oae_id": oae_id}
            )
            data = result.fetchone()[0]
            summary = {
                'activities': {},
                'milestone': {},
                'initiatives': {},
            }
            for item in data:
                if item['anio'] is None:
                    continue
                type_reg = item['type_reg']
                year     = int(item['anio'])
                count    = int(item['count_reg'])
                summary[type_reg][year] = count
            return summary
        except Exception as e:
            return None


    def extract_and_order_table_data(self, data_json, required_dim_name, required_inst_label):
        available_data = {}
        for dimension in data_json:
            if dimension.get("dimension_name") == required_dim_name:
                found_instrument = False
                for instrument in dimension.get("instrument", []):
                    if instrument.get("instrument_label") == required_inst_label:
                        found_instrument = True
                        for subdimension in instrument.get("subdimension", []):
                            sub_name = subdimension.get("subdimension_name")
                            score_data = subdimension.get("score_oae", [{}])[0]
                            percentage = score_data.get("score_percentage")
                            if isinstance(percentage, float):
                                percentage_str = f'{percentage:.0f}%'
                            prioritized_bool   = score_data.get("prioritized", False)
                            brecha_priorizada  = "Sí" if prioritized_bool else ""
                            available_data[sub_name] = {
                                "percentage": percentage_str,
                                "prioritized": brecha_priorizada
                            }
                        break
                if found_instrument:
                    break
        return available_data


    def format_date(self, d):
        try:
            if not d:
                return "--"
            if isinstance(d, datetime):
                return d.strftime("%d-%m-%Y")
            return datetime.fromisoformat(d).strftime("%d-%m-%Y")
        except Exception as e:
            logging.error("❌ Error al convertir la fecha")
            return "--"

    def get_filename(self, oae_id):
        codigo_dipres = db.session.query(OaeModel.codigo_dipres).filter(
            OaeModel.id == oae_id
        ).scalar()
        return f"{codigo_dipres}_plan_td.pdf"


    def get_objetive_by_oae(self, oae_id):
            objetive_instance = OaeObjetiveModel.query.filter_by(oae_id=oae_id).first()
            if not objetive_instance or objetive_instance.objetive=="":
                return None
            else:
                return objetive_instance.objetive
