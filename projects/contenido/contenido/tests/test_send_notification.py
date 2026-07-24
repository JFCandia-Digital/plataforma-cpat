import unittest, os, logging, json
from app.functions import send_notification

logger = logging.getLogger(__name__)

class TestFlask(unittest.TestCase):

    @unittest.skip("No pasa en DEV")
    def test_send_email(self):
        recipients = ["amora@digital.gob.cl"]
        subject = "TEST NOTIFICATION"
        message = "TEST NOTIFICATION"

        response = send_notification.send_notification_service(recipients, subject, message)
        self.assertEqual(response.status_code, 200)
