import responses

from dataclasses import asdict
from email.header import Header
from faker import Faker
from unittest import TestCase

from app.notifications.encryptors import NotificationEncryptor
from app.notifications.models import Notification
from app.notifications.services import DGDEmailNotificationService

from tests.mocks.responses import mock_dgd_notification_service_call

fake = Faker()


class FakeNotificationEncryptor(NotificationEncryptor):
    """
    Fake notification encryptor.
    """

    def encrypt_notification(self, notification: Notification) -> Notification:
        return notification


class TestNotificationService(TestCase):

    def setUp(self):
        self.notification = Notification(subject=fake.sentence(), body=fake.paragraph())
        self.notification_service = DGDEmailNotificationService(notification_encryptor=FakeNotificationEncryptor())

    @responses.activate
    def test_dgd_notification_service(self):
        encoded_sender_name = Header('Catálogo de Procedimiento Administrativo y Trámite', 'utf-8').encode()
        from_ = f'"{encoded_sender_name}" <{self.notification_service.sender_email}>'
        to = [fake.free_email()]
        recipients = [fake.free_email() for _ in range(100)]  # 100 recipients
        mock_dgd_notification_service_call(
            request_body={
                'from': from_,
                'to': to,
                'bcc': recipients,
                **asdict(self.notification)
            },
        )
        self.notification_service.send_notification(
            to=to,
            recipients=recipients,
            notification=self.notification
        )
