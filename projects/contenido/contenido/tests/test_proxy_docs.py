import unittest, os, logging, json
import boto3
import io
from moto import mock_s3
from app.docs import find_documents

logger = logging.getLogger('test')

@mock_s3
class TestFlask(unittest.TestCase):

    def setUp(self):

        os.environ['TIME_ZONE'] = os.getenv('TIME_ZONE',"America/Santiago")
        os.environ['REDIS_HOST']=os.getenv('REDIS_HOST','localhost')
        os.environ['REDIS_PORT']=os.getenv('REDIS_PORT',6379) 
        #Para base de datos:
        os.environ['DB_HOST']=os.getenv('DB_HOST',"localhost")
        os.environ['DB_PASS']=os.getenv('DB_PASS',"123456")
        os.environ['DB_USER']=os.getenv('DB_USER',"")
        os.environ['DB_DATABASE']=os.getenv('DB_DATABASE',"postgres")
        os.environ['LOG_CONFIG'] = os.getenv('LOG_CONFIG',"./config/log_config.yaml")

        s3 = boto3.client("s3", region_name="us-east-1")
        s3.create_bucket(Bucket="mybucket") 
        os.environ['S3_BUCKET_NAME'] = os.getenv('S3_BUCKET_NAME','mybucket')
        os.environ['S3_BUCKET_PREFIX'] = os.getenv('S3_BUCKET_PREFIX', 'test')

        from app.proxy import app
        self.app = app.test_client()
        #Establcer las variables de ambiente.

    def test_crud_documentos(self):
        """
        Test para la creacion, edicion y eliminacion de metadata de documentos
        """
        self.__test_post_documentos()
        self.__test_patch_documentos()
        self.__test_delete_documentos()

    def __test_post_documentos(self):
        """
        Test para subir la metadata de un archivo
        """
        URL_DOCS = '/contenidos/documentos'
        test_headers = {'oae': 1 , 'rut' : 1, "Content-Type": "application/json" }

        # Probar que no se puedan insertar registros vacios:
        response = self.app.post(URL_DOCS, data= "{}", headers= test_headers ) 
        self.assertEqual(response.status_code, 422)


        with open('tests/data/payload1.json','r') as jfile:
            payload = jfile.read()

            response = self.app.post(URL_DOCS, data = payload , headers= test_headers ) 
            self.assertEqual(response.status_code, 201)
            
            # Probar que no se puedan insertar dos veces el mismo documento:
            response = self.app.post(URL_DOCS, data = payload , headers= test_headers ) 
            self.assertEqual(response.status_code, 409)

    def __test_patch_documentos(self):
        """
        Test para editar la metadata de un archivo
        """
        test_headers = {'oae': 1 , 'rut' : 1, "Content-Type": "application/json" }
        URL_DOCS = '/contenidos/documentos'

        id = "69a84c23-a5f9-4530-8713-1a5cb0fdde76"

        # no se envia el id

        with open('tests/data/payload2.json','r') as jfile:
            payload = json.loads(jfile.read())


        # se envia un id existente en BD
        response = self.app.patch(f'{URL_DOCS}', data = json.dumps(payload) , headers=test_headers)
        logger.debug(f'Response: {response.status_code} {response.data}')
        logger.debug(f'{URL_DOCS}')
        logger.debug(f'Payload: {payload}')
        self.assertEqual(response.status_code, 201 )

        # Verificar que los datos se han actualizado
        response = self.app.get(URL_DOCS, query_string={'id': id}, headers=test_headers)
        self.assertEqual(response.status_code, 200)
        data = response.data.decode('utf-8')
        result = json.loads(data)
        self.assertEqual(result['items'][0]['doc_title'], 'NUEVO Manual de usuario.pdf')
        
        # se envia un id no existente
        id_no_existe = "69a84c23-a5f9-4530-8713-1a5cb0fdde77"
        response = self.app.patch(f'URL_DOCS/{id_no_existe}', data=json.dumps(payload), headers=test_headers)
        self.assertEqual(response.status_code, 404 )

    def __test_delete_documentos(self):
        """
        Test para eliminar la metadata de un archivo
        """
        URL_DOCS = '/contenidos/documentos'
        
        id = '69a84c23-a5f9-4530-8713-1a5cb0fdde76'
        response = self.app.delete(f'{URL_DOCS}/{id}')
        self.assertEqual(response.status_code, 200)

        id_no_existe = '69a84c23-a5f9-4530-8713-1a5cb0fdde77'
        response = self.app.delete(f'{URL_DOCS}/{id_no_existe}')
        self.assertEqual(response.status_code, 404)
