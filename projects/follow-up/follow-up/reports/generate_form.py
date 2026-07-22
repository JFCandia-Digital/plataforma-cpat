import os
import json
import base64
import logging
from io import BytesIO
from flask import jsonify
from weasyprint import HTML

class FormPdfCollection:
    def __init__(self):
        self.logo_path = "images/logo.png"
        
    def generatePdf(self, data, form_id, update_at):
        try:
            form_data = data[0].get_json()
            form_id   = form_data.get('id')

            sections_html = ""
            for i, section in enumerate(form_data.get('section', []), 1):
                questions_html = ""
                for j, q in enumerate(section.get('question', []), 1):
                    resps_html = ""
                    responses = q.get('responses', [])
                    if responses:
                        for r in responses:
                            meta = r.get('meta_data', {})
                            if meta:
                                if meta.get('numerator_response') is not None and meta.get('denominator_response') is not None:
                                    ans_text = f"{meta.get('numerator_response')} / {meta.get('denominator_response')}"
                                else:
                                    ans_text = meta.get('text_response', '')
                                resps_html += f'<div class="response-item">{ans_text}</div>'
                    else:
                        resps_html = '<span style="color: #999; font-style: italic;">Sin respuesta registrada</span>'

                    q_desc = f'<div class="question-desc">{q.get("description")}</div>' if q.get("description") else "Sin descripción registrada"
                    optional_label = " (Opcional)" if q.get('optional') else ""
                    questions_html += f'''
                    <div class="question-block">
                        <div class="question-text">{j}. {q.get('text', '')}{optional_label}</div>
                        {q_desc}
                        <div class="answer-box">
                            {resps_html}
                        </div>
                    </div>
                    '''

                sections_html += f'''
                <div class="section-container">
                    <div class="section-badge">SECCIÓN {i}</div>
                    <div class="section-body">
                        <div class="section-name">{section.get('name', '')}</div>
                        {questions_html}
                    </div>
                </div>
                '''

            html_content = f'''
            <!DOCTYPE html>
            <html lang="es">
            <head>
                <meta charset="UTF-8">
                <style>{self._get_pdf_styles()}</style>
            </head>
            <body>
                <div class="header">
                    <img src="{self.logo_path}" alt="Logo">
                </div>
                <div class="main-title">{form_data.get('name', 'Sin Nombre')}</div>
                <div class="main-content">
                    <div class="form-header">
                        <div class="form-desc">{form_data.get('description', 'Sin descripción')}</div>
                    </div>
                    {sections_html}
                <div class="update">Última modificación: {update_at}</div>
                </div>
            </body>
            </html>
            '''
            filename   = f"{'formulario_'}{form_id}{'.pdf'}"
            for name in ['weasyprint', 'cairocffi', 'fontTools']:
                logging.getLogger(name).setLevel(logging.CRITICAL)
            pdf_buffer = BytesIO()
            HTML(string=html_content, base_url=os.getcwd()).write_pdf(target=pdf_buffer)
            #HTML(string=html_content, base_url=".").write_pdf(filename)
            pdf_bytes   = pdf_buffer.getvalue()
            encoded_pdf = base64.b64encode(pdf_bytes).decode('utf-8')
            return jsonify({
                "filename": filename,
                "pdf_base64": encoded_pdf
            })
        except Exception as e:
            logging.error(f"Error al generar formulario en PDF: {str(e)}")
            return None




    def _get_pdf_styles(self):
        return '''
            @page { 
                size: A4; 
                margin: 1.5cm; 
                @bottom-right {
                    content: counter(page);
                    font-size: 10pt;
                    color: #555;
                }
            }
            body { 
                font-family: Arial, sans-serif; 
                color: #333; 
                background: white; 
                padding: 0; 
                margin: 0; 
                line-height: 1.4; 
            }
            
            .header {
                text-align: right;
                padding-top: 0mm; 
                padding-bottom: 6mm; 
                padding-right: 0cm;
            }
            .header img {
                width: 102.4mm;
                height: 16.7mm;
            }

            .main-title {
                text-align: center;
                font-size: 14pt;
                font-weight: bold;
                color: #1a237e;
                margin-bottom: 1mm;
                text-transform: uppercase;
            }

            .main-content {
                margin: 0 -1.5cm; 
                padding: 1cm 1.5cm;
                min-height: 20cm;
            }

            .form-header { 
                background: white; 
                border-radius: 8px; 
                padding: 15px 20px; 
                border: 1px solid #e0e6ed; 
                margin-bottom: 25px; 
            }
            .form-desc { font-size: 10px; color: #7f8c8d; text-transform: uppercase; }
            
            .section-container { margin-bottom: 30px; }
            .section-badge { 
                background: #3949ab; color: white; padding: 6px 15px; 
                border-radius: 4px 4px 0 0; font-size: 11px; font-weight: bold; 
                display: inline-block;
            }
            .section-body { 
                background: white; border: 1.5px solid #3949ab; 
                border-radius: 0 8px 8px 8px; padding: 20px; 
            }
            .section-name { color: #3949ab; margin: 0 0 15px 0; font-size: 15px;
                 border-bottom: 1px solid #eee; padding-bottom: 5px; }

            .question-block { margin-bottom: 18px; page-break-inside: avoid; }
            .question-text { font-weight: bold; font-size: 13px; color: #2c3e50; }
            .question-desc { 
                font-size: 11px; color: #546e7a; margin-top: 5px; font-style: italic; 
                background: #fafafa; padding: 8px; border-left: 3px solid #cfd8dc; 
            }
            .update { 
                font-size: 11px; color: #546e7a; margin-top: 5px; font-style: italic; 
                background: #fafafa; padding: 8px; text-align: center;
            }
            .answer-box { 
                background: #eef2f7; border-radius: 6px; padding: 12px; 
                font-size: 12px; color: #1a237e; font-weight: 500; border: 1px solid #d1d9e6; margin-top: 5px;
            }
            .response-item { margin-bottom: 4px; }
        '''