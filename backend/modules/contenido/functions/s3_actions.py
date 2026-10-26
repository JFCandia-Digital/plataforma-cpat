import boto3
import os
import logging
from urllib.parse import quote
from botocore.config import Config
from botocore.exceptions import ClientError
from backend.modules.contenido.models.errors import PresignedUrlException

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
    """Lee el objeto. Si la extensión del dump (.11, .1) no coincide con .pdf, prueba por uuid."""
    s3 = s3_client()
    key = f"{prefix}/{file_name}" if prefix else file_name
    try:
        obj = s3.get_object(Bucket=bucket_name, Key=key)
    except ClientError as e:
        code = (e.response.get("Error") or {}).get("Code") or ""
        stem = file_name.rsplit(".", 1)[0] if file_name else ""
        pref = f"{prefix}/{stem}" if prefix and stem else stem
        if code in {"NoSuchKey", "404", "NotFound"} and pref:
            listed = s3.list_objects_v2(Bucket=bucket_name, Prefix=pref, MaxKeys=8)
            # Solo el mismo uuid con otra extensión: no otro documento cuyo id empiece igual ni subcarpetas
            hits = [k for k in (c.get("Key") for c in (listed.get("Contents") or []))
                    if k and k.startswith(f"{pref}.") and "/" not in k[len(pref):]]
            if hits:
                key = hits[0]
                logger.info(f"get_object fallback key={key} (pedido {file_name})")
                obj = s3.get_object(Bucket=bucket_name, Key=key)
            else:
                logger.info(f"get_object falló bucket={bucket_name} key={key}: {e}")
                raise PresignedUrlException(e)
        else:
            logger.info(f"get_object falló bucket={bucket_name} key={key}: {e}")
            raise PresignedUrlException(e)
    body = obj["Body"].read()
    content_type = obj.get("ContentType") or "application/octet-stream"
    if file_name.endswith(".pdf") and (not content_type or content_type == "application/octet-stream"):
        content_type = "application/pdf"
    return body, content_type
