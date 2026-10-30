import logging
from flask import request
import os, requests, base64, json
from backend.modules.contenido.models.resources import SendNotificationSchema
from backend.modules.contenido.models.errors import SendNotificationException
from email.header import Header
from backend.shared.auditoria_service.collector import register_record
logger = logging.getLogger(__name__)


def send_notification_service(to: list[str], subject: str, message: str, sender_name: str, bcc: list[str]):
    """
    Funcion para enviar mensajes a los usuarios

    :param to: mail to display
    :param bcc: hidden recipients
    """

    logger.info("Ingresando a la funcion send_notification_service")

    try:
        subject = base64.b64encode(subject.encode('utf-8')).decode('utf-8')
        message = base64.b64encode(message.encode('utf-8')).decode('utf-8')
        sender_name = Header(sender_name, 'UTF-8').encode()
        headers = {
            'User-Agent': 'Mozilla/5.0',
            'X-API-KEY': os.getenv('EMAIL_API_KEY')
        }

        body = {
            'from': f"\"{sender_name}\" <{os.getenv('EMAIL_FROM_ADDRESS')}>",
            'to': to,
            'bcc': bcc,
            'subject': subject,
            'body': message
        }

        response = requests.post(os.getenv('EMAIL_API_URL'), headers=headers, json=body)

    except Exception as e:
        raise SendNotificationException(e)

    return response


def simple_notification_connector(notification_data: SendNotificationSchema, id_registro=1, audit=None):
    logger.info("Ingresando a la funcion send_notification")
    body = notification_data["body"]
    message = generar_template_correo(body)
    subject_template = ("{subject}")
    subject_obj = notification_data["subject"]
    subject = subject_template.format(subject=subject_obj)
    sender_name = "Catálogo de Procedimiento Administrativo y Trámite"
    to_service = [os.getenv('DEFAULT_NOTIFICATION_EMAIL', 'tramites@digital.gob.cl')]

    corte_cantidad_emails = 30

    #lista_completa = list(set(notification_data["recipients"]))
    #lista = lista_completa[:6]
    lista = list(set(notification_data["recipients"]))
    cantidad_emails = len(lista)

    entorno_dev = str(os.getenv('ENV', ''))
    if not entorno_dev == 'prod':
        subject += ' - DEVEL'
        logger.info(f"{subject}")

    lotes = [lista[i:i + corte_cantidad_emails] for i in range(0, cantidad_emails, corte_cantidad_emails)]

    status_final = 200

    for item in lotes:
        lote_status = 200
        notif_err = None

        try:
            resp = send_notification_service(
                to=to_service,
                bcc=item,
                subject=subject,
                message=message,
                sender_name=sender_name
            )
            # Si el servicio retorna status_code o tupla, validamos
            if hasattr(resp, 'status_code') and resp.status_code not in (200, 201, 202):
                lote_status = resp.status_code
                notif_err = f"Servicio respondió {resp.status_code}"
                status_final = lote_status
            elif isinstance(resp, int) and resp not in (200, 201, 202):
                lote_status = resp
                notif_err = f"Servicio respondió {resp}"
                status_final = lote_status
        except Exception as e:
            logger.error(f"Error al enviar lote {item}: {e}")
            lote_status = 500
            notif_err = str(e)
            status_final = 500

        try:
            record = audit._create_record(
                request, 
                seccion='administracion/notificaciones', 
                request_method='POST',
                data_detalle={
                    'id_record': id_registro,
                    'status': lote_status,
                    'notification_msg': notif_err
                }
            )

            # Sobrescribir 'detalle' para garantizar que SOLO vayan los correos de este lote
            try:
                detalle_obj = json.loads(record.get('detalle', '{}'))
            except Exception:
                detalle_obj = {}

            detalle_obj['recipients'] = item
            detalle_obj['status'] = lote_status
            detalle_obj['notification_msg'] = notif_err
            record['detalle'] = json.dumps(detalle_obj, ensure_ascii=False)

            # Encolar el registro
            register_record(audit._queue, record)
        except Exception as e:
            logger.error(f"Error al registrar auditoría de lote: {e}")

    return status_final


def generar_template_correo(body):
    url = 'https://cms-cpat-prod.s3-us-west-2.amazonaws.com/uploads/' \
          'filer_public_thumbnails/filer_public/b5/b5/' \
          'b5b5761d-0836-4f7f-b992-545e20c13fba/cpat-blanco.png__850x250_q85_height-250_subsampling-2_width-850.png'

    html_template = f'<div style="border: 1px solid #ddd; border-radius: 8px; ' \
                    f'padding: 16px; max-width: 100%; font-family: Arial, ' \
                    f'sans-serif; color: #333;"> Estimado sr(a),<br><br>' \
                    f'{body} ' \
                    f'<br><p><span style="color: rgb(0, 0, 0);">Equipo de procedimientos ' \
                    f'administrativos y tramitaciones<br>Secretaría de Gobierno Digital<br>' \
                    f'Ministerio de Hacienda<br>' \
                    f'</span></p>' \
                    f'<p><a href="https://cpat.gob.cl/" target="_blank" >' \
                    f'<img src={url} height="100px" style="background:#0a3f75"></a></p><div>'

    return html_template