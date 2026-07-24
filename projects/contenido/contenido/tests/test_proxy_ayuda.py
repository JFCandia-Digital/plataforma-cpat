import unittest, os, logging, json

logger = logging.getLogger(__name__)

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

    def test_crud_help_doc(self):
        """
        Test para CRUD de ayuda
        """
        #Insertar datos
        self.__test_post_help_doc()
        #Ahora modifica
        self.__test_patch_help_doc()
        #Finalmente se elimina
        self.__test_delete_help_doc()

    def __test_post_help_doc(self):
        """
        Test para crear contenido de ayuda.
        El registro debe ser ÚNICO.
        El registro debe tener los campos obligatorios:
            id, titulo, contenido, pagina.
        """
        URL = "/contenidos/ayuda"
        # Realizar la solicitud POST para crear un registro nuevo
        headers_ok = {'rut': 1 , 'oae' : 1, 'Content-Type': 'application/json'}

        payload = {
            "module": "Usuarios y perfiles",
            "section": "Usuarios y perfiles",
            "title": "Pantallas de equipo de trabajo de la institución",
            "is_active": 'true',
            "content": "Lorem ipsum",
            "updated_by": 123
            }

        response = self.app.post(URL, data=json.dumps(payload), headers=headers_ok)
        self.assertEqual(response.status_code, 201)


    def __test_delete_help_doc(self):

        response = self.app.get(f"/contenidos/ayuda")
        data = json.loads(response.data.decode())["items"][0]
        id = data['id']

        response = self.app.delete(f"/contenidos/ayuda/{id}")
        self.assertEqual(response.status_code, 200)

        # delete not existing id
        id = 999999
        response = self.app.delete(f"/contenidos/ayuda/{id}")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(json.loads(response.data.decode())['message'], "Id no encontrado")


    def __test_patch_help_doc(self):
        '''
        Test patch a field from help content
        '''
        headers_ok = {'rut': 1 , 'oae' : 1, "Content-Type" : "application/json"}

        # get the first item
        response = self.app.get(f"/contenidos/ayuda")
        data = response.data.decode('utf-8')
        result = json.loads(data)
        id = result['items'][0]['id']

        # Realizar la solicitud PATCH para editar "title"
        payload = {
            "id": id,
            "module": "NUEVOS Usuarios y perfiles",
            "section": "Usuarios y perfiles",
            "title": "Nuevo título del contenido",
            "is_active": 'true',
            "content": "Lorem ipsum",
            "last_update": "2023-08-21T12:34:56Z",
            "updated_by": 123
            }

        response = self.app.patch("/contenidos/ayuda"
                                  , data=json.dumps(payload)
                                  , headers=headers_ok)
        self.assertEqual(response.status_code, 200)

        # Verificar que el registro se ha editado
        response = self.app.get(f"/contenidos/ayuda/{id}")
        data = json.loads(response.data.decode())["items"][0]
        self.assertEqual(data['module'],"NUEVOS Usuarios y perfiles")
