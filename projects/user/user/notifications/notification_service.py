import os, json
import requests
import logging
from typing import List
from dataclasses import asdict
from email.header import Header
from abc import ABC, abstractmethod
from notifications.model import Notification
from notifications.encryptors import NotificationEncryptor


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
    email_api_key: str = os.getenv('EMAIL_API_KEY', 'm4dqXoU5EA1kRLm0eP7Zy4TXRJknmP5daBFP18a1')
    email_api_url: str = os.getenv('EMAIL_API_URL', 'https://api2-ses.digital.gob.cl/v1/send-email')
    sender_email: str  = os.getenv('EMAIL_FROM_ADDRESS', 'no-reply@digital.gob.cl')

    def __init__(self, notification_encryptor: NotificationEncryptor):
        self.notification_encryptor = notification_encryptor

    def send_notification(self, recipients: List[str], notification: Notification, **kwargs) -> None:
        encoded_sender_name = Header('Sistema de Transformación Digital', 'UTF-8').encode()
        attachment = kwargs.get('attachment')            
        try:
            encrypted_notification = self.notification_encryptor.encrypt_notification(notification)
            payload = asdict(encrypted_notification)
            if attachment:
                payload['files'] = [attachment]

            for recipient in recipients:
                response = requests.post(
                    url=self.email_api_url,
                    headers={
                        'User-Agent': 'Mozilla/5.0',
                        'X-API-KEY': self.email_api_key,
                        'Content-Type': 'application/json'
                    },
                    json={
                        'from': f'"{encoded_sender_name}" <{self.sender_email}>',
                        'to': [recipient],
                        **payload
                    }
                )
                #print("STATUS:", response.status_code)
                #print("TEXT:", response.text)
                response.raise_for_status()
        except Exception as e:
            logging.error(f"Error: {str(e)}", exc_info=True)

