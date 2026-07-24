import unittest, os, logging, json


logger = logging.getLogger('test')


class TestFlask(unittest.TestCase):

    def setUp(self):

        # Establece los valores de las variables de entorno
        os.environ['TIME_ZONE'] = os.getenv('TIME_ZONE',"America/Santiago")
        os.environ['REDIS_HOST']=os.getenv('REDIS_HOST','localhost')
        os.environ['REDIS_PORT']=os.getenv('REDIS_PORT',6379) 
        os.environ['DB_HOST']=os.getenv('DB_HOST',"localhost")
        os.environ['DB_PASS']=os.getenv('DB_PASS',"123456")
        os.environ['DB_USER']=os.getenv('DB_USER',"postgres")
        os.environ['DB_DATABASE']=os.getenv('DB_DATABASE',"postgres")
        # os.environ['LOG_CONFIG'] = os.getenv('LOG_CONFIG', "./config/log_config.yaml")

        from app.proxy import app
        self.app = app.test_client()

    def test_crud_noti_template(self):
        """
        Test de CRUD de noti_template
        """
        # Crear
        self.__test_post_notification()
        # Modificar
        self.__test_put_notification()
        # get by id:
        self.__test_get_notification_by_id()
        # Eliminar
        self.__test_delete_notification()

    def __test_post_notification(self):
        """
        Test de POST de noti_template
        """

        URL = '/contenidos/notificaciones'

        # read data/notification_post.json
        with open('tests/data/notification_post.json', 'r') as json_file:
            notification_payload = json.load(json_file)

        response = self.app.post(URL, json = notification_payload)
        self.assertEqual(response.status_code, 201)

        del notification_payload['from_id']
        response = self.app.post(URL, json = notification_payload)
        self.assertEqual(response.status_code, 422)


    def __test_put_notification(self):
        """
        Test de PUT de noti_template
        """

        URL = '/contenidos/notificaciones'

        # get the document ID of the previously created notification
        response = self.app.get(URL)
        notification_id = json.loads(response.data)['items'][0]['id']
        logger.info(f'notification_id: {notification_id}')

        headers = {'oae': 1 , 'rut' : 1, "Content-Type": "application/json" }
        
        # read data/notification_post.json
        with open(os.path.join(os.path.dirname(__file__), 'data/notification_post.json')) as json_file:
            notification_payload = json.load(json_file)

        # add id to payload
        notification_payload['id'] = notification_id
        # edit notification_payload
        notification_payload['subject'] = 'updated subject from test'

        response = self.app.put(URL, json=notification_payload, headers=headers)
        self.assertEqual(response.status_code, 200)

        # Test with no id
        del notification_payload['id']
        response = self.app.put(URL, json=notification_payload, headers=headers)
        self.assertEqual(response.status_code, 422)

        # Test with no existing id
        notification_payload['id'] = "09370b7b-724b-4640-b8d3-d09e3dde2c39"
        response = self.app.put(URL, json=notification_payload, headers=headers)
        self.assertEqual(response.status_code, 404)

    def __test_delete_notification(self):
        """
        Test de DELETE de notification
        """

        URL = '/contenidos/notificaciones'

        # get the document ID of the previously created notification
        response = self.app.get(URL)
        notification_id = json.loads(response.data)['items'][0]['id']

        # test delete
        response = self.app.delete(f'{URL}/{notification_id}')
        self.assertEqual(response.status_code, 200)

        # test delete with no id
        response = self.app.delete(f'{URL}/')
        self.assertEqual(response.status_code, 404)

        # test delete with not existing id
        response = self.app.delete(f'{URL}/09370b7b-724b-4640-b8d3-d09e3dde2c39')
        self.assertEqual(response.status_code, 404)

    def __test_get_notification_by_id(self):
        """
        Test de GET de noti_template
        """

        URL = '/contenidos/notificaciones'

        # get the document ID of the previously created notification
        response = self.app.get(URL)
        notification_id = json.loads(response.data)['items'][0]['id']

        response = self.app.get(f'{URL}/{notification_id}')
        self.assertEqual(response.status_code, 200)
