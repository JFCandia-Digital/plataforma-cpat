import unittest, os, logging

logger = logging.getLogger('test')


class TestFlask(unittest.TestCase):

    def setUp(self):

        os.environ['TIME_ZONE'] = os.getenv('TIME_ZONE',"America/Santiago")
        os.environ['REDIS_HOST']=os.getenv('REDIS_HOST','localhost')
        os.environ['REDIS_PORT']=os.getenv('REDIS_PORT',6379) 
        #Para base de datos:
        os.environ['DB_HOST']=os.getenv('DB_HOST',"localhost")
        os.environ['DB_PASS']=os.getenv('DB_PASS',"123456")
        os.environ['DB_USER']=os.getenv('DB_USER',"postgres")
        os.environ['DB_DATABASE']=os.getenv('DB_DATABASE',"postgres")
        os.environ['LOG_CONFIG'] = os.getenv('LOG_CONFIG',"./config/log_config.yaml")


        from app.proxy import app
        self.app = app.test_client()

    def test_faq(self):
        URL_FAQ = '/ayuda/preguntas_frecuentes'

        response = self.app.get(URL_FAQ)
        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.json, dict)
        self.assertIsInstance(response.json['items'], list)


    def test_manuals(self):
        URL_MANUALS = '/ayuda/manuales'

        response = self.app.get(URL_MANUALS)
        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.json, dict)
        self.assertIsInstance(response.json['items'], list)


    def test_help_desk(self):
        URL_HELP_DESK = '/ayuda/mesa_ayuda'

        response = self.app.get(URL_HELP_DESK)
        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.json, dict)
        self.assertIsInstance(response.json['items'], list)
