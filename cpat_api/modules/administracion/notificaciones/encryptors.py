import base64
import logging

from abc import ABC, abstractmethod

from cpat_api.modules.administracion.notificaciones.exceptions import EncryptNotificationError
from cpat_api.modules.administracion.notificaciones.models import Notification

logger = logging.getLogger(__name__)


class NotificationEncryptor(ABC):
    """
    Abstract class for notification encryptors.
    """

    @abstractmethod
    def encrypt_notification(self, notification: Notification) -> Notification:
        """
        Encrypts a notification object.
        """


class Base64NotificationEncryptor(NotificationEncryptor):
    """
    Concrete class for Base64 notification encryptor.
    """

    def encrypt_notification(self, notification: Notification) -> Notification:
        """
        Encrypts a notification object. The subject and body attributes will be
        encoded in base64.

        :param notification: Notification object instance.
        :return: Encrypted notification.
        """
        try:
            subject = base64.b64encode(notification.subject.encode('utf-8')).decode('utf-8')
            body = base64.b64encode(notification.body.encode('utf-8')).decode('utf-8')
        except Exception:
            logger.exception('Ocurrió un error al encriptar la notifiación.')
            raise EncryptNotificationError
        else:
            return Notification(subject=subject, body=body)