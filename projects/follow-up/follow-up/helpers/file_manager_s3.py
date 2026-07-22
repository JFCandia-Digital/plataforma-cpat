import logging
import boto3
import os
import requests

class FileManagerS3:

    def __init__(self):
        self.aws_access_key_id = os.environ.get('AWS_ACCESS_KEY_ID')
        self.aws_secret_access_key = os.environ.get('AWS_SECRET_ACCESS_KEY')
        self.bucket_name = os.environ.get('AWS_BUCKET')
        self.expiration_time = 600

    def upload_file(self, file, filename):
        try:
            s3 = boto3.client('s3',
                              aws_access_key_id=self.aws_access_key_id,
                              aws_secret_access_key=self.aws_secret_access_key)

            s3_response = s3.upload_fileobj(file, self.bucket_name, filename)
            return True
        except Exception as e:
            logging.error(f"Error al subir archivo {e}")
            return False

    def delete_file(self, filename):
        try:
            s3 = boto3.client('s3',
                              aws_access_key_id=self.aws_access_key_id,
                              aws_secret_access_key=self.aws_secret_access_key)

            s3_response = s3.delete_object(Bucket=self.bucket_name, Key=filename)
            status_code = s3_response['ResponseMetadata']['HTTPStatusCode']
            return True if status_code == 204 else False
        except Exception as e:
            logging.error(f"Error al eliminar archivo {e}")
            return False

    def presigned_file_url(self, filename):
        try:
            s3 = boto3.client('s3',
                              aws_access_key_id=self.aws_access_key_id,
                              aws_secret_access_key=self.aws_secret_access_key)

            url_prefirmada = s3.generate_presigned_url(
                'get_object',
                Params={'Bucket': self.bucket_name, 'Key': filename},
                ExpiresIn=self.expiration_time,
            )
            return True, url_prefirmada
        except Exception as e:
            logging.error(f"Error al obtener la url de descarga del archivo {e}")
            return False, None

    def download_file(self, filename, local_path):
        try:
            s3 = boto3.client('s3',
                              aws_access_key_id=self.aws_access_key_id,
                              aws_secret_access_key=self.aws_secret_access_key)

            s3.download_file(self.bucket_name, filename, local_path)
            return True
        except Exception as e:
            logging.error(f"Error downloading file '{filename}' from S3: {e}")
            return False

    def file_exists(self, key):
        try:
            s3 = boto3.client(
                's3',
                aws_access_key_id=self.aws_access_key_id,
                aws_secret_access_key=self.aws_secret_access_key
            )
            s3.head_object(Bucket=self.bucket_name, Key=key)
            return True
        except s3.exceptions.ClientError as e:
            if e.response['Error']['Code'] == '404':
                return False
            logging.error(f"Error checking file existence in S3: {e}")
            return False


    def list_files(self, folder):
        s3_files = []
        try:
            s3 = boto3.client('s3',
                              aws_access_key_id=self.aws_access_key_id,
                              aws_secret_access_key=self.aws_secret_access_key)
            response = s3.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=folder
            )
            if 'Contents' in response:
                for item in response['Contents']:
                    s3_files.append(item['Key'])
            return s3_files
        except Exception as e:
            return []


    """
    def check_presigned_file_url(self, url):
        try:
            response = requests.head(url)
            if response.status_code == 200:
                logging.info("La URL es válida y el objeto existe.")
                return True
            else:
                return False
        except Exception as e:
            logging.error(f"Error al consultar la url {e}")
            return False
    """