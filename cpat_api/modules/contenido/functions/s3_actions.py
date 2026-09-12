import boto3
import os
import logging
from urllib.parse import quote
from botocore.config import Config
from botocore.exceptions import ClientError
from cpat_api.modules.contenido.models.errors import PresignedUrlException

logger = logging.getLogger(__name__)


def _s3_region():
    region = (os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION") or "us-west-2").strip()
    if not region or region.startswith("#{"):
        region = "us-west-2"
    return region


def s3_client():
    """Cliente S3 en us-west-2 + virtual-host. Sin región el presign cae en s3.amazonaws.com y el GET da 400."""
    return boto3.client(
        "s3",
        region_name=_s3_region(),
        config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}),
    )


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
    s3 = s3_client()
    try:

        params = {
            'Bucket': bucket_name,
            'Key': f'{prefix}/{file_name}'
        }

        if file_alias:
            safe = quote(str(file_alias).replace("\r", "").replace("\n", ""), safe=".")
            params['ResponseContentDisposition'] = f"attachment; filename*=UTF-8''{safe}"

        url = s3.generate_presigned_url(
                ClientMethod=action,
                Params=params,
                ExpiresIn = expires_in
            )
    except ClientError as e:
        logger.info(f"No se pudo obtener la url prefirmada. Bucket:{os.getenv('S3_BUCKET_NAME')}, 'Key':{file_name}" )
        raise PresignedUrlException(e)
    return url


def get_s3_object(bucket_name: str, prefix: str, file_name: str):
    """Lee el objeto. El SPA usa este stream same-origin; no hace fetch al bucket (CORS/400)."""
    s3 = s3_client()
    key = f"{prefix}/{file_name}" if prefix else file_name
    try:
        obj = s3.get_object(Bucket=bucket_name, Key=key)
    except ClientError as e:
        logger.info(f"get_object falló bucket={bucket_name} key={key}: {e}")
        raise PresignedUrlException(e)
    body = obj["Body"].read()
    content_type = obj.get("ContentType") or "application/octet-stream"
    return body, content_type
