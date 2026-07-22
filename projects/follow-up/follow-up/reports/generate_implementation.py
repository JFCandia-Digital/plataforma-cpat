import os, uuid
import base64
import logging
from io import BytesIO
from config.db import db
from flask import jsonify, request
from sqlalchemy import text
from weasyprint import HTML
from datetime import datetime
from models import ActivityMilestoneModel, OaeModel, QuestionModel, SectionModel, ResponsesModel, FormModel
from helpers.utils import f_period_state, get_milestones_by_year, get_stage3_summary, get_dimensions


class IMPLEMENTATION:
    def __init__(self):
        self.logo_path = "images/logo.png"

    def _render_implementation(self, oae_id, is_draft):        
        current_year         = str(datetime.now().year)
        period_state         = f_period_state(oae_id, request.headers.get('x-rol-name'))
        implement_sent_at    = period_state.get("implement").get("implement_sent_at")
        sent_at              = datetime.fromisoformat(implement_sent_at) if implement_sent_at else None
        payload, status_code = get_milestones_by_year(oae_id)
        initiatives_table    = self._parse_payload_for_totals(payload)
        summary_table        = self._stage3_summary(oae_id)

        dimensions_table, adequacy_milestones = self._generate_dimensions_tables(payload, current_year, oae_id)
        adequacy_table = self. _generate_adequacy_table(adequacy_milestones)
        form           = self._get_form(oae_id)
        html_content   = self._assemble_html(is_draft, period_state.get("oae_name"), sent_at, initiatives_table, summary_table, dimensions_table, current_year, adequacy_table, form)
        filename       = self._get_pdf_filename(oae_id, 'implementation')
        return self._download_implementation(html_content, filename)

    def _assemble_html(self, is_draft, institution_name, sent_at, table1, summary, dimensions, current_year, adequacy_table, form):
        styles = self._get_design_styles()
        watermark_html = ""
        if is_draft:
            watermark_html = '<div class="watermark">Documento borrador</div>'
        texto = ""
        report = f'''
            <!DOCTYPE html>
            <html lang="es">
            <head>
                <meta charset="utf-8">
                <style>{styles}</style>
            </head>
            <body>
                <div class="header">
                    <img src="{self.logo_path}" alt="Logo">
                </div>
                {watermark_html}    
                <div class="title-container">
                    <div class="title">Sistema de Transformación Digital (PMG- MEI)</div>
                    <div class="title">Informe implementación del plan de transformación digital</div>
                    <div class="title">año {current_year}</div>
                </div>
                <div class="content">
                    <p>
                        De acuerdo con en el requisito técnico 1, Etapa 3 del Sistema de Transformación Digital (PMG -MEI) {current_year} en donde se establece que “La institución implementa el plan de transformación digital para el año t y registra su avance”, cuyo literal b) señala “La institución informa el avance de implementación considerando:
                    </p>
                    <ul class="requirements-list">
                        <li>Resultado de los indicadores</li>
                        <li>Hitos cumplidos y sus medios de verificación</li>
                        <li>Eventuales adecuaciones en el plan y las justificaciones que correspondan.</li>
                    </ul>'''
        if sent_at:
            report+=f'''
            <p>
                En dicho contexto, la institución {institution_name} informe el avance en la implementación de su plan de transformación digital correspondiente al periodo {current_year} a la red de Gobierno Digital de la Secretaría de Gobierno Digital del Ministerio de Hacienda, con fecha {sent_at.strftime('%d-%m-%Y')} a las {sent_at.strftime('%H:%M')}, a través de la plataforma de reporte del Sistema de Transformación Digital (<a href="https://std.digital.gob.cl/">https://std.digital.gob.cl/</a>).
            </p>'''
        report+=f'''
            <ol class="ol-bold">1.  Iniciativas de transformación digital comprometidas</ol>
            <p>
                A continuación se presenta un resumen del plan de transformación digital con el número de compromisos por año de acuerdo con el horizonte de trabajo de 3 a 5 años.
            </p>                    
            <table class="report-table">
                <thead>
                    {table1["thead"]}
                </thead>
                <tbody>
                    {table1["tbody"]}
                </tbody>
            </table>
            <ol class="ol-bold">2.  Avance de la implementación del plan de transformación digital año {current_year}</ol>
            <p>
               En relación al avance del plan de transformación digital, la institución declara el siguiente estado de cumplimiento:
            </p> 
            <ol style="padding-left: 15mm;">2.1 Resultados indicadores de avance del plan de transformación digital {current_year}</ol>
            <p>A continuación se presentan los indicadores de progreso de las iniciativas de transformación digital e hitos del plan.</p> 
            <div class="summary">
                {summary}
            </div>
            <ol style="padding-left: 15mm;">2.2 Descripción avance implementación plan de transformación digital año {current_year}</ol>
            <p>La institución presenta a continuación los principales hallazgos obtenidos de la implementación
            del plan de transformación digital:</p>
            {form}
            <ol class="ol-bold">3. Progreso de hitos comprometidos el {current_year}</ol>
            <p>De acuerdo a lo reportado en la plataforma de reporte del Sistema, se presenta en detalle el estado de cumplimiento de cada uno de los hitos cuya fecha de término corresponde al año
            {current_year}. Esta información se muestra desagregada por dimensión de transformación digital y por iniciativa.</p>
            <div class="summary">
                {dimensions}
            </div>
            '''
        if adequacy_table:
            report+=f'''
                <ol class="ol-bold">4. Adecuación del plan de transformación digital</ol>
                <p>En el marco de la implementación del Plan de Transformación Digital, la institución podrá
                    solicitar, de manera justificada, la adecuación de la fecha de término de un hito final. A
                    continuación, se presentan los hitos cuya fecha fue adecuada durante el año {current_year}.</p>
                <div class="summary">
                    {adequacy_table}
                </div>
            '''
        report+=f'''
            </div>
            </body>
            </html>
        '''
        return report



    def _get_form(self, oae_id):
        stage_3_form_subquery = (
            db.session.query(FormModel.id)
            .filter(FormModel.stage == 3)
            .limit(1)
            .scalar_subquery()
        )
        form_data = (
            db.session.query(
                QuestionModel.text.label("question"),
                ResponsesModel.meta_data['text_response'].as_string().label("response")
            )
            .select_from(FormModel)
            .join(SectionModel, SectionModel.form_id == FormModel.id)
            .join(QuestionModel, QuestionModel.section_id == SectionModel.id)
            .outerjoin(
                ResponsesModel, 
                (ResponsesModel.question_id == QuestionModel.id) & 
                (ResponsesModel.oae_id == str(oae_id))
            )
            .filter(
                FormModel.id == stage_3_form_subquery,
                QuestionModel.type != 'File_uploap'
            )
            .order_by(
            SectionModel.sequence.asc(),
            QuestionModel.sequence.asc()
            )
            .all()
        )
        if not form_data:
            return ""
        html_blocks = []
        for row in form_data:
            question_text = row.question
            response_text = row.response or " "
            html_blocks.append(f"""
                <ol>• {question_text}</ol>
                <div class="pdf-textarea">{response_text}</div>
            """)
        return "".join(html_blocks)


    def _generate_dimensions_tables(self, payload, current_year, oae_id):
        year_data = payload.get(current_year)
        dimensions= get_dimensions(oae_id)
        html_dimensions = []        
        adequacy_milestones = []
        for dim in year_data:
            dim_name = dim.get("dimension")
            inst_label = dim.get("instrument_label")
            dimension_key = next((k for k, v in dimensions.items() if v["dimension_name"] == dim_name and v["instrument_label"] == inst_label), dim_name)
            html_dimensions.append(f'<ol class="ol-bold">• Dimensión de {dimension_key}</ol>')     
            for sub in dim.get("subdimensions"):
                score_percentage = sub.get("score_percentage") if sub.get("score_percentage") else "0 %"
                for ini in sub.get("initiatives"):
                    ini_name   = ini.get("initiative")      
                    milestones = ini.get("milestones", [])              
                    valid      = [m for m in milestones if not m.get("not_applicable")]
                    proc_ind   = f"{(sum(1 for m in valid if m.get('completed')) / len(valid)) * 100:.1f}%" if valid else "0 %"
                    '''html_dimensions.append(f"""
                        <p style="font-weight: bold">
                            Iniciativa ({ini_name})
                        </p>
                    """)                '''  
                    html_dimensions.append(f"""
                        <p style="font-weight: bold">
                            {ini_name}<br>Indicador de proceso {proc_ind}&nbsp;Indicador de resultado {score_percentage} %
                        </p>
                    """)            
                    html_dimensions.append("""
                    <table class="report-table">
                        <thead>
                            <tr>
                                <th style="width: 30%;">Nombre del hito</th>
                                <th style="width: 15%;">Fecha de finalización</th>
                                <th style="width: 15%;">Estado</th>
                                <th style="width: 15%;">Tipo de hito</th>
                                <th style="width: 25%;">Adjunta medio de verificación</th>
                            </tr>
                        </thead>
                        <tbody>
                    """)
                    for m in milestones:
                        justification = "No"
                        milestone = m.get("milestone")
                        type_m    = m.get("type_milestone")
                        if type_m == 'Intermedio':
                             justification = "-"
                        else:
                            if m.get('not_applicable') and m.get('filename_notapplicable'):
                                justification = "Sí"
                            else:
                                if type_m == 'Final' and m.get("filename"):  
                                    justification = "Sí"
                                if m.get('postponed'):
                                    if m.get('filename_postponed'): 
                                        justification = "Sí"
                                    adequacy_milestones.append({"initiative": ini_name, "name": milestone, "date": m.get('end_date'), "reason": m.get('adequacy_status'), "justification": justification})
                        is_completed = m.get("completed")
                        status = "Cumplido" if is_completed else "No cumplido"
                        html_dimensions.append(f"""
                            <tr>
                                <td style ="text-align: justify;">{milestone}</td>
                                <td>{self._format_date(m.get("end_date"))}</td>
                                <td>{status}</td>
                                <td>Hito {type_m}</td>
                                <td>{justification}</td>
                            </tr>
                        """)
                    html_dimensions.append("""
                        </tbody>
                    </table>
                    <br>
                    """)
        return "".join(html_dimensions), adequacy_milestones


    def _generate_adequacy_table(self, adequacy_milestones):
        html_adequacy = []
        if not adequacy_milestones:
            return []
        v_postponed = dict(db.session.execute(text("SELECT * FROM plan.v_postponed_description")).fetchall())
        html_adequacy.append("""
         <table class="report-table">
            <thead>
                <tr>
                    <th style="width: 20%;">Nombre del hito</th>
                    <th style="width: 20%;">Nombre de la iniciativa</th>
                    <th style="width: 20%;">Fecha de finalización adecuada</th>
                    <th style="width: 20%;">Motivo</th>
                    <th style="width: 20%;">Adjunta justificación</th>
                </tr>
            </thead>
            <tbody>""")
        for am in adequacy_milestones:
            reason = am.get('reason')
            if reason:
                final_reason = f"• {v_postponed.get(int(reason))}"
                reason_style = 'style="text-align: justify;"'
            else:
                final_reason = "-"
                reason_style = 'style="text-align: center;"'            
            html_adequacy.append(f"""
                <tr>
                    <td style ="text-align: justify;">{am.get('initiative')}</td>
                    <td style ="text-align: justify;">{am.get('name')}</td>
                    <td>{self._format_date(am.get('date'))}</td>
                    <td {reason_style}>{final_reason}</td>
                    <td>{am.get('justification')}</td>
                </tr>
            """)
        html_adequacy.append("""
            </tbody>
        </table> """)           
        return "".join(html_adequacy)


    def _format_date(self, raw_date):
        if raw_date: 
            dt = datetime.fromisoformat(raw_date.replace("Z", ""))
            final_date = dt.strftime("%d/%m/%Y") 
        else: final_date = '-'
        return final_date


    def _get_pdf_filename(self, oae_id, type_):
        oae      = db.session.query(OaeModel).filter(OaeModel.id == oae_id).first()
        codigo   = oae.codigo.replace("-", "")
        new_uuid = uuid.uuid4()
        id_      = str(new_uuid).split('-')[-1]
        filename = f"{codigo}_{type_}_{id_}.pdf"
        return filename


    def _stage3_summary(self, oae_id):
        e3_summary = get_stage3_summary(oae_id)
        if not e3_summary:
            return ""
        columns_config = [
            [
                ("Iniciativas cumplidas",   "pct_with_start_ini", "0%"),
                ("Iniciativas en progreso", "pct_with_progress_ini", "0%"),
                ("Iniciativas sin iniciar", "pct_without_start_ini", "0%")
            ],
            [
                ("Hitos cumplidos",   "pct_with_start_mil", "0%"),
                ("Hitos en progreso", "pct_with_progress_mil", "0%"),
                ("Hitos sin iniciar", "pct_without_start_mil", "0%"),
                ("Hitos postergados", "total_postponed", "0")
            ]
        ]
        columns_html = []
        for col in columns_config:
            items_html = "".join(f"""
                <div class="summary-item">
                    <span class="summary-label">{label}</span>
                    <div class="summary-filler-line">
                        <span class="summary-number">{e3_summary.get(key, default)}</span>
                    </div>
                </div>
            """ for label, key, default in col)
            columns_html.append(f'<div class="summary-column">{items_html}</div>')
        return f"""
        <div class="summary-container">
            <div class="summary-columns-wrapper">
                {"".join(columns_html)}
            </div>
        </div>
        """


    def _parse_payload_for_totals(self, payload):
        years = sorted([key for key in payload.keys()], key=int)
        counts = {
            "activities": {y: 0 for y in years},
            "milestones": {y: 0 for y in years},
            "initiatives": {y: 0 for y in years}
        }
        for year in years:
            year_data = payload.get(year)
            for dim in year_data:
                for sub in dim.get("subdimensions"):
                    for ini in sub.get("initiatives"):
                        counts["initiatives"][year] += 1
                        milestones = ini.get("milestones")
                        counts["milestones"][year] += len(milestones)
                        for m in milestones:
                            activities = m.get("activities", m.get("activities_milestones"))
                            counts["activities"][year] += len(activities)
        thead_html      = f'<tr><th style="width: 40%;"></th>' + "".join([f"<th>{y}</th>" for y in years]) + "</tr>"
        row_activities  = '<tr><td class="row-label">Total de actividades</td>' + "".join([f"<td>{counts['activities'][y]}</td>" for y in years]) + "</tr>"
        row_milestones  = '<tr><td class="row-label">Total de hitos</td>' + "".join([f"<td>{counts['milestones'][y]}</td>" for y in years]) + "</tr>"
        row_initiatives = '<tr><td class="row-label">Total de iniciativas</td>' + "".join([f"<td>{counts['initiatives'][y]}</td>" for y in years]) + "</tr>"
        return {
            "thead": thead_html,
            "tbody": f"{row_activities}\n{row_milestones}\n{row_initiatives}"
            }


    def _download_implementation(self, html_content, filename):
        for name in ['weasyprint', 'cairocffi', 'fontTools']:
            logging.getLogger(name).setLevel(logging.CRITICAL)
        pdf_buffer = BytesIO()
        HTML(string=html_content, base_url=".").write_pdf(pdf_buffer)
        #HTML(string=html_content, base_url=".").write_pdf(filename)
        pdf_bytes   = pdf_buffer.getvalue()
        encoded_pdf = base64.b64encode(pdf_bytes).decode('utf-8')
        return jsonify({
            "filename": filename,
            "pdf_base64": encoded_pdf
        })


    def _get_design_styles(self):
        return '''
            @page {
                size: A4;
                margin: 40mm 25mm 25mm 25mm; 
                @top-center { content: element(header); }
                @bottom-right {
                    content: counter(page);
                    font-family: 'Arial';
                    font-size: 11pt;
                }
            }
            body {
                font-family: 'Arial';
                font-size: 11pt;
                margin: 0;
                margin-bottom: 1mm;
            }
            .header {
                position: running(header);
                text-align: center;
                padding-top: 5mm; 
            }
            .header img {
                width: 170mm;
                height: auto;
            }
            .title-container {
                text-align: center;
                margin-top: 1mm; 
                margin-bottom: 5mm; 
            }
            .title {
                font-family: 'Arial';
                font-weight: bold;
                font-size: 11pt;
                margin: 0;
            }
            .content {
                font-family: 'Arial';
                font-size: 10pt;
                text-align: justify;
            }
            .content p {
                margin-bottom: 5mm;
                text-indent: 0;
                line-height: 1.45;
            }
            .requirements-list {
                margin-top: 3mm;
                margin-bottom: 5mm;
            }
            .requirements-list li {
                font-family: 'Arial';
                font-size: 10pt;
                margin-bottom: 1mm;
                list-style-type: disc;
            }
            a {
                color: #0056b3;
                text-decoration: underline;
            }
            .section-list {
                font-weight: bold;
                list-style-type: number;
                font-size: 10pt;
                margin-bottom: 5mm;
            }
            .report-table {
                width: 100%;
                border-collapse: collapse;
                margin-top: 5mm;
                margin-bottom: 2mm;
                font-family: inherit;;
                font-size: inherit;
            }
            .report-table th, .report-table td {
                border: 1px solid #000000;
                padding: 6px 10px;
                height: 4mm;
                vertical-align: middle;
                font-size: inherit;
            }
            .report-table th {
                font-weight: bold;
                text-align: center;
            }
            .report-table td {
                text-align: center; 
            }
            .report-table td.row-label {
                text-align: left;
                font-weight: normal;
            }
            .report-table tr {
                page-break-inside: avoid;
                break-inside: avoid; 
            }
            .report-table thead {
                display: table-row-group !important;
            }
            .ol-bold{
                font-weight: bold;
                font-size: inherit;
                margin-top: 8mm;
                margin-bottom: 5mm;
            }
            .summary-container {
                width: 100%;
                font-family: inherit;
                font-size: inherit;   
                margin-top: 25px;
                margin-bottom: 25px;
                color: #000000;
            }
            .summary-columns-wrapper {
                display: flex;
                justify-content: space-between;
            }
            .summary-column {
                width: 46%;
            }
            .summary-item {
                display: flex;
                align-items: flex-end; 
                margin-bottom: 6px;
            }
            .summary-label {
                white-space: nowrap;
                padding-right: 6px;
            }
            .summary-filler-line {
                flex-grow: 1;
                display: flex;
                justify-content: flex-end; 
                border-bottom: 1px solid #000000; 
                margin-bottom: 3px; 
                padding-right: 10px;
            }
            .summary-number {
                font-size: inherit; 
                line-height: 1.1;    
            }
            .summary-unit {
                padding-left: 4px;
                min-width: 15px;
                text-align: left;
            }   
            .pdf-textarea {
                display: block;               
                width: 100%;
                border: 1px solid #000000;  
                padding: 10px 12px;        
                min-height: 20mm;          
                box-sizing: border-box;
                font-family: inherit;
                font-size: inherit;              
                page-break-inside: avoid;
                break-inside: avoid;                
                white-space: pre-wrap;    
                text-align: justify !important; 
            }   
            .watermark {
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
                }    
        '''