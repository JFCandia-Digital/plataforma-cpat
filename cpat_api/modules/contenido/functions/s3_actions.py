import boto3
import os
import logging
from botocore.config import Config
from botocore.exceptions import ClientError
from cpat_api.modules.contenido.models.errors import PresignedUrlException

logger = logging.getLogger(__name__)

def generate_presigned_url(action:str, bucket_name:str, prefix:str, file_name:str, file_alias:str = None, expires_in:int = 3600):
    """
    Función que genera una presigned url para descarga y carga de archivos
    Args:
        action (str): Acción a realizar [put_object, read_object]
        bucket_name (str): Nombre del bucket
        prefix (str): Prefijo del bucket
        file_name (str): Nombre del archivo
    Returns:
        url (str): Url generada
    """
    logger.info(f'Entering {generate_presigned_url.__name__} function.')
    logger.info(f'Param "action" value: {action}')
    logger.info(f'Param "bucket_name" value: {bucket_name}')
    logger.info(f'Param "prefix" value: {prefix}')
    logger.info(f'Param "file_name" value: {file_name}')
    logger.info(f'Param "expires_in" value: {expires_in}')
    s3 = boto3.client('s3', config=Config(signature_version='s3v4'))
    try: 

        params = {
            'Bucket': bucket_name,
            'Key': f'{prefix}/{file_name}'
        }

        if file_alias:
            params['ResponseContentDisposition'] = f'attachment; filename={file_alias}'

        url = s3.generate_presigned_url(
                ClientMethod=action,
                Params=params, 
                ExpiresIn = expires_in
            )
    except ClientError as e:
        logger.info(f"No se pudo obtener la url prefirmada. Bucket:{os.getenv('S3_BUCKET_NAME')}, 'Key':{file_name}" )
        raise PresignedUrlException(e)
    return url

