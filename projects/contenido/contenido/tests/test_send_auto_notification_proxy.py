import unittest, os, logging, json
logger = logging.getLogger(__name__)


class TestSendAutoNotificationProxy(unittest.TestCase):
    def setUp(self):
        from app.proxy import app
        self.app = app.test_client()
        self.headers = {'rut': 1,
                        'oae' : 1,
                        'perfil': 1,
                        'Content-Type': 'application/json'}

    @unittest.skip('Temporal')
    def test_send_auto_notification(self):
        URL = "/contenidos/auto_notification"

        payload = {
            "notificationId" : 3,
            "bodyParameters" : {
                "nombre": "Enrique Zarate",
                "perfil": "CTD"
            },
            "subjectParameters": {'mes': 'octubre'},
            "recipients": ["ezarate@arkho.io"]
        }

        response = self.app.post(URL, json=payload)
        self.assertEqual(response.status_code, 200)