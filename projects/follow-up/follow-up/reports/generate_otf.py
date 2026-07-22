import os
import base64
import logging
import hashlib
from io import BytesIO
from config.db import db
from flask import request
from weasyprint import HTML
from models import GeneratedFileModel, OtfModel
from helpers.utils import get_otf_filename, current_time
from helpers.file_manager_s3 import FileManagerS3 as filemanagers3


class OTF:
    def __init__(self):
        self.logo_path = "images/logo.png"

    def _render_and_upload_otf(self, oae_id, data, stage): 
        try:
            filename       = get_otf_filename(oae_id, stage)
            date           = data['bodyParameters']['date']
            hours          = data['bodyParameters']['hours']
            institution    = data['bodyParameters']['institution']
            formatted_date = date.replace('-', '/') + ' ' + hours

            data_otf = db.session.query(OtfModel).filter(
                OtfModel.label == stage,
                OtfModel.deleted_at.is_(None)
            ).scalar()

            body = data_otf.body

            if body:
                values = {
                  "date": formatted_date,
                  "institution": institution
                }
                html_content = self._assemble_html(body.format(**values), data_otf.title)
                path_name    = f"{os.environ.get('AWS_CERT_DIRECTORY', 'comprobante')}/{filename}"

                for name in ['weasyprint', 'cairocffi', 'fontTools']:
                    logging.getLogger(name).setLevel(logging.CRITICAL)
                #HTML(string=html_content, base_url=os.getcwd()).write_pdf(target=pdf_buffer)
                #HTML(string=html_content, base_url=".").write_pdf(filename)
                pdf_bytes = HTML(string=html_content, base_url=os.getcwd()).write_pdf()
                pdf_buffer = BytesIO(pdf_bytes)
                pdf_buffer.seek(0)
                filemanager = filemanagers3()
                upload_flag = filemanager.upload_file(pdf_buffer, path_name)
                if upload_flag:
                    otf = GeneratedFileModel.query.filter_by(type_file="otf", oae_id=oae_id, period_id=data['period_id']).first()
                    if otf:
                        otf.name = path_name; otf.update_at = current_time()
                    else:
                        params = {"type_file": "otf", "name": path_name, "oae_id": oae_id, "period_id": data['period_id'], "stage": stage}
                        otf    = GeneratedFileModel(**params)        
                        db.session.add(otf)
                    db.session.commit()
                    base64_content = base64.b64encode(pdf_bytes).decode('utf-8') 
                    checksum = hashlib.sha256(pdf_bytes).hexdigest()  
                    return {
                        "file_name": filename, 
                        "content": base64_content,
                        "checksum": checksum
                    }
                else: 
                    logging.error(f"An error occurred while uploading the OTF {filename}")
                    return None
        except Exception as e:
            logging.error(f"An error occurred while generating or uploading the OTF: {filename} - Error -> {e}")
            return None



    def _assemble_html(self, body_content, title):
        styles = self._get_design_styles()
        return f'''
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
                <div class="title">{title}</div>
                <br>
                {body_content}
                <div class="footer">
                    Atentamente,<br/>
                    Red de Gobierno Digital
                </div>
            </body>
            </html>
        '''


    def _get_design_styles(self):
        return '''
            @page {
                size: A4;
                margin: 35mm 25mm 25mm 25mm; 
                @top-center { content: element(header); }
                @bottom-right {
                    content: counter(page);
                    font-size: 10pt;
                    color: #555;
                    padding-right: 1cm;
                }
            }
            body {
                font-family: Arial, sans-serif;
                font-size: 11pt;
                line-height: 1.4;
                text-align: justify;
                margin: 0;
            }
            .title {
                text-align: center;
                font-weight: bold;
                font-size: 14pt;
                margin: 0;
                line-height: 1.2;
            }
            .header {
                position: running(header);
                text-align: center;
                padding-top: 5mm; 
            }
            .header img {
                width: 102.4mm;
                height: 16.7mm;
            }
            .number-list {
                list-style-type: decimal;
                padding-left: 12mm;
                margin-bottom: 4mm;
            }
            .number-list li { margin-bottom: 3mm; }
            .footer {
                text-align: center;
                margin-top: 20mm;
            }
        '''
