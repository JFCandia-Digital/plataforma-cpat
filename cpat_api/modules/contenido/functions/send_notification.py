import logging
import os, requests, base64
from cpat_api.modules.contenido.models.resources import SendNotificationSchema
from cpat_api.modules.contenido.models.errors import SendNotificationException
from email.header import Header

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

        logger.debug(f"headers de send_notifcation{headers}")
        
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


def simple_notification_connector(notification_data: SendNotificationSchema):
    '''
    Funcion que toma el subject, body y recipients de una notificacion y
    lo envía al motor de notificaciones.
    '''

    logger.info("Ingresando a la funcion send_notification")
    body = notification_data["body"]
    message = generar_template_correo(body)
    subject_template = ("{subject}")
    subject_obj = notification_data["subject"]
    subject = subject_template.format(subject=subject_obj)
    sender_name = "Catálogo de Procedimiento Administrativo y Trámite"
    to_service = [os.getenv('DEFAULT_NOTIFICATION_EMAIL', 'tramites@digital.gob.cl')]   # por regla de negocio

    corte_cantidad_emails = 40
    lista = list(set(notification_data["recipients"])) # por regla de negocio, los recipientes deben estar ocultos
    cantidad_emails = len(lista)
    lista_auxiliar = []

    logger.info(f" var_sg_name {os.getenv('SW_AGENT_NAME')}")
    entorno_dev = str(os.getenv('SW_AGENT_NAME', ''))
    if entorno_dev == 'cpat-contenidos-devel':
        subject += ' - DEVEL'
        logger.info(f"{subject}")

    if cantidad_emails > corte_cantidad_emails:
        lista_auxiliar = [lista[i:i + corte_cantidad_emails] for i in range(0, cantidad_emails, corte_cantidad_emails)]

    if len(lista_auxiliar) > 1:
        for item in lista_auxiliar:
            sent_reponse = send_notification_service(
                to=to_service,
                bcc=item,
                subject=subject,
                message=message,
                sender_name=sender_name
            )
    else:
        sent_reponse = send_notification_service(
            to=to_service,
            bcc=lista,
            subject=subject,
            message=message,
            sender_name=sender_name
        )
    return sent_reponse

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