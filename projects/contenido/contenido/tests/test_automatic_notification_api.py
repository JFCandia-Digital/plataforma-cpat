from faker import Faker
from unittest import TestCase
from unittest.mock import patch

from app.notification import create_auto_notification, delete_auto_notification
from app.proxy import create_app

fake = Faker()


class TestAutomaticNotificationAPI(TestCase):
    resource_path = '/contenidos/auto_notification'

    def setUp(self):
        # Flask app context
        self.app = create_app()
        self.app_context = self.app.app_context()
        self.app_context.push()
        self.client = self.app.test_client()

        # Notification
        self.notification = create_auto_notification({
            'subject': 'Test subject {{param1}} {{param2}}',
            'body': 'Test body {{param1}} {{param2}}',
            'from_id': 1,
            'updated_by': 1,
            'is_active': True
        })

    def tearDown(self):
        delete_auto_notification(self.notification['id'])
        self.app_context.pop()

    @patch('app.notifications.services.DGDEmailNotificationService.send_notification')
    def test_send_automatic_notification_api(self, mock_send_notification):
        """
        Test send automatic notification API.
        """
        payload = {
            'notificationId': self.notification['id'],
            'bodyParameters': {
                'param1': 'value1',
                'param2': 'value2',
            },
            'subjectParameters': {
                'param1': 'value1',
                'param2': 'value2',
            },
            'recipients': [fake.free_email() for _ in range(10)],  # 10 recipients
        }
        mock_send_notification.return_value = None
        response = self.client.post(self.resource_path, json=payload)
        mock_send_notification.assert_called_once()
        self.assertEqual(response.status_code, 200)

