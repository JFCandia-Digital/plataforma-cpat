import logging
import os
import requests

from abc import ABC, abstractmethod
from dataclasses import asdict
from email.header import Header
from requests.exceptions import RequestException
from typing import List

from cpat_api.modules.administracion.notificaciones.encryptors import NotificationEncryptor
from cpat_api.modules.administracion.notificaciones.exceptions import EncryptNotificationError, SendNotificationException
from cpat_api.modules.administracion.notificaciones.models import Notification

logger = logging.getLogger(__name__)


class NotificationService(ABC):
    """
    Abstract class for notification services.
    """
    @abstractmethod
    def send_notification(self, to: List[str], recipients: List[str], notification: Notification) -> None:
        """
        Sends a notification to a notification service.
        """


class DGDEmailNotificationService(NotificationService):
    """
    Concrete class for DGD email notification service.
    """
    email_api_key: str = os.getenv('EMAIL_API_KEY')
    email_api_url: str = os.getenv('EMAIL_API_URL')
    sender_email: str = os.getenv('EMAIL_FROM_ADDRESS')

    def __init__(self, notification_encryptor: NotificationEncryptor):
        self.notification_encryptor = notification_encryptor

    def send_notification(self, to: List[str], recipients: List[str], notification: Notification) -> None:
        logger.info('Enviando notificación por correo electrónico mediante el servicio de notificaciones de DGD.')
        encoded_sender_name = Header('Catálogo de Procedimiento Administrativo y Trámite', 'UTF-8').encode()
        try:
            encrypted_notification = self.notification_encryptor.encrypt_notification(notification)
            response = requests.post(
                url=self.email_api_url,
                headers={
                    'User-Agent': 'Mozilla/5.0',
                    'X-API-KEY': self.email_api_key
                },
                json={
                    'from': f'"{encoded_sender_name}" <{self.sender_email}>',
                    'to': to,
                    'bcc': recipients,
                    **asdict(encrypted_notification)
                }
            )
            response.raise_for_status()
        except (EncryptNotificationError, RequestException):
            logger.exception('Ocurrió un error al enviar la notificación por correo electrónico.')
            raise SendNotificationException
