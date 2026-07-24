import unittest, os, boto3, io, logging
from moto import mock_s3
from app.docs import find_documents

logger = logging.getLogger('test')

@mock_s3
class TestFlask(unittest.TestCase):
    """
    Clase de pruebas para generación de presigned URL para descarga
    y subida de un archivo
    """

    def setUp(self):

        os.environ['LOG_CONFIG'] = os.getenv('LOG_CONFIG',"./config/log_config.yaml")

        # para S3. inject enviroment variables
        s3 = boto3.client("s3", region_name="us-east-1")
        s3.create_bucket(Bucket="mybucket") 
        os.environ['S3_BUCKET_NAME'] = os.getenv('S3_BUCKET_NAME','mybucket')
        os.environ['S3_BUCKET_PREFIX'] = os.getenv('S3_BUCKET_PREFIX', 'test')

        from app.proxy import app
        self.app = app.test_client()
        

    def test_upload_and_download(self):
        """
        Test para generar la pre-signed URL para su subida y descarga
        """
        # upload signed_url
        self.__test_upload_url()
        # download signed_url
        self.__test_generate_download_presigned_url()

    def __test_upload_url(self):
        """
        Test para generar un presigned URL para subir un archivo
        """
        URL = '/contenidos/upload_file_url'
        id_doc = '69a84c23-a5f9-4530-8713-1a5cb0fdde76'
        document_type = 'pdf'
        # Subir un archivo PDF a traves del form-data

        response = self.app.get(f'{URL}?id={id_doc}&document_type={document_type}')
        
        print(f'Response: {response}')
        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.content_type, 'application/json')


    def __test_generate_download_presigned_url(self):
        """
        Test para generar un presigned URL para descargar un archivo
        """
        URL = '/contenidos/download_file_url'
        id_doc = '69a84c23-a5f9-4530-8713-1a5cb0fdde76'
        document_type = 'pdf'
        doc_title = 'test'
        response = self.app.get(f'{URL}?id={id_doc}&document_type={document_type}&doc_title={doc_title}')
        # Print response data
        data = response.get_json()
        print(f'Response: {data}')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content_type, 'application/json')
