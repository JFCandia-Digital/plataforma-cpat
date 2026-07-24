import unittest, os, logging, json
logger = logging.getLogger(__name__)


class TestFlask(unittest.TestCase):
    def setUp(self):
        os.environ['TIME_ZONE'] = os.getenv('TIME_ZONE',"America/Santiago")
        os.environ['REDIS_HOST']=os.getenv('REDIS_HOST','localhost')
        os.environ['REDIS_PORT']=os.getenv('REDIS_PORT',"6379")
        os.environ['DB_HOST']=os.getenv('DB_HOST',"localhost")
        os.environ['DB_PASS']=os.getenv('DB_PASS',"123456")
        os.environ['DB_USER']=os.getenv('DB_USER',"postgres")
        os.environ['DB_DATABASE']=os.getenv('DB_DATABASE',"postgres")
        os.environ['LOG_CONFIG'] = os.getenv('LOG_CONFIG',"./config/log_config.yaml")
        from app.proxy import app
        self.app = app.test_client()
    def test_crud_help_doc(self):
        """
        Test para CRUD de ayuda
        """
        #Insertar datos
        self.__test_post_auto_notification()
        #Lectura de datos
        self.__test_get_auto_notification()
        #Ahora modifica
        self.__test_patch_auto_notification()
        #Finalmente se elimina
        self.__test_delete_auto_notification()

    def __test_post_auto_notification(self):
        """
        Test para crear contenido de ayuda.
        El registro debe ser ÚNICO.
        """
        URL = "/contenidos/notificaciones_automaticas"
        headers_ok = {'rut': 1 , 'oae' : 1, 'perfil': 1, 'Content-Type': 'application/json'}

        with open('tests/data/auto_notification_post.json', 'r') as json_file:
            notification_payload = json.load(json_file)

        response = self.app.post(URL, json = notification_payload, headers = headers_ok)
        self.assertEqual(response.status_code, 201)

        del notification_payload['is_active']
        response = self.app.post(URL, json = notification_payload)
        self.assertEqual(response.status_code, 422)

    def __test_get_auto_notification(self):
        """
        Test para leer contenido de ayuda.
        """
        URL = "/contenidos/notificaciones_automaticas"
        # get the last element
        response = self.app.get(URL)
        data = response.data.decode('utf-8')
        result = json.loads(data)
        id = result['items'][0]['id']
        qry_params = {'id': id}

        response = self.app.get(URL, query_string=qry_params)
        self.assertEqual(response.status_code, 200)

    def __test_patch_auto_notification(self):
        """
        Test para modificar contenido de ayuda.
        """
        URL = "/contenidos/notificaciones_automaticas"
        headers_ok = {'rut': 1 , 'oae' : 1, 'perfil': 1, 'Content-Type': 'application/json'}

        with open('tests/data/auto_notification_post.json', 'r') as json_file:
            notification_payload = json.load(json_file)

        notification_payload["id"] = 1
        notification_payload["subject"] = "Nuevo subject de la notificacion"

        response = self.app.put(URL, json=notification_payload, headers=headers_ok)
        self.assertEqual(response.status_code, 200)

    def __test_delete_auto_notification(self):
        """
        Test para eliminar contenido de ayuda.
        """
        URL = "/contenidos/notificaciones_automaticas"

        # get the last element to delete
        response = self.app.get(URL)
        data = response.data.decode('utf-8')
        result = json.loads(data)
        id = result['items'][0]['id']

        qry_params = {'id': id}
        response = self.app.delete(URL, query_string=qry_params)
        self.assertEqual(response.status_code, 200)

        id_not_found = 999999
        qry_params = {'id': id_not_found}
        response = self.app.delete(URL, query_string=qry_params)
        self.assertEqual(response.status_code, 404)
