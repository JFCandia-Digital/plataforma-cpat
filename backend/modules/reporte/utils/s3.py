import logging
import os
import re
from typing import Dict, Optional, Tuple
from urllib.parse import unquote, urlparse

import boto3
from boto3.exceptions import S3UploadFailedError
from botocore.client import Config
from botocore.exceptions import ClientError, NoCredentialsError, ProfileNotFound

from backend.aws_env import prefer_access_keys

logger = logging.getLogger(__name__)

_REGION_RE = re.compile(r"^[a-z]{2}(?:-[a-z0-9]+)+-\d+$")
_BUCKET_REGION_CACHE: Dict[str, str] = {}
_LAST_RESORT_REGION = "us-west-2"
_SIN_CREDENCIALES_S3 = "No hay credenciales de S3 en este proceso."


def _valid_region(value: Optional[str]) -> Optional[str]:
    region = (value or "").strip()
    if not region or region.startswith("#{"):
        return None
    if _REGION_RE.match(region):
        return region
    return None


def env_region() -> Optional[str]:
    return _valid_region(os.getenv("AWS_REGION")) or _valid_region(os.getenv("AWS_DEFAULT_REGION"))


def _headers_region(payload: dict) -> Optional[str]:
    headers = (payload.get("ResponseMetadata") or {}).get("HTTPHeaders") or {}
    return _valid_region(headers.get("x-amz-bucket-region"))


def _s3_config():
    return Config(signature_version="s3v4", s3={"addressing_style": "virtual"})


def _s3_client(region: str):
    """Cert: rol del pod. Notebook: llaves del .env. Sin perfil suelto."""
    prefer_access_keys()
    try:
        return boto3.client("s3", region_name=region, config=_s3_config())
    except ProfileNotFound as exc:
        raise RuntimeError(_SIN_CREDENCIALES_S3) from exc


def _probe_client():
    """Solo si no hay AWS_REGION. Timeout corto: el este no sale del clúster."""
    prefer_access_keys()
    region = env_region() or "us-east-1"
    config = Config(
        signature_version="s3v4",
        connect_timeout=3,
        read_timeout=3,
        retries={"max_attempts": 1},
        s3={"addressing_style": "virtual"},
    )
    try:
        return boto3.client("s3", region_name=region, config=config)
    except ProfileNotFound as exc:
        raise RuntimeError(_SIN_CREDENCIALES_S3) from exc


def _region_from_probe(bucket: str) -> Optional[str]:
    probe = _probe_client()
    try:
        resp = probe.head_bucket(Bucket=bucket)
        return _headers_region(resp)
    except ClientError as exc:
        region = _headers_region(exc.response or {})
        if region:
            return region
        try:
            loc = probe.get_bucket_location(Bucket=bucket)
            constraint = loc.get("LocationConstraint")
            if not constraint:
                return "us-east-1"
            return _valid_region(constraint) or str(constraint)
        except ClientError:
            return None
    except (NoCredentialsError, Exception):
        logger.exception("No se pudo leer la región del bucket %s", bucket)
        return None


def bucket_region(bucket: Optional[str]) -> str:
    """Región para subir y firmar. AWS_REGION o AWS_DEFAULT_REGION mandan.

    Cambiar de zona es cambiar esa variable en el values del ambiente. El probe
    a us-east-1 solo corre si no hay variable: desde el clúster esa consulta no
    tiene salida y deja el reporte colgado.
    """
    if not bucket:
        return env_region() or _LAST_RESORT_REGION
    cached = _BUCKET_REGION_CACHE.get(bucket)
    if cached:
        return cached

    region = env_region() or _region_from_probe(bucket) or _LAST_RESORT_REGION
    _BUCKET_REGION_CACHE[bucket] = region
    return region


def s3_region(bucket: Optional[str] = None) -> str:
    return bucket_region(bucket)


def create_s3_client(bucket: Optional[str] = None):
    return _s3_client(bucket_region(bucket))


def create_s3_resource(bucket: Optional[str] = None):
    region = bucket_region(bucket)
    prefer_access_keys()
    try:
        return boto3.resource("s3", region_name=region, config=_s3_config())
    except ProfileNotFound as exc:
        raise RuntimeError(_SIN_CREDENCIALES_S3) from exc


def parse_s3_url(url: str) -> Optional[Tuple[str, str]]:
    """Bucket y key desde un GET prefirmado (virtual-host o path-style)."""
    if not url or not isinstance(url, str):
        return None
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None
    host = parsed.netloc.split("@")[-1].split(":")[0]
    path = unquote(parsed.path.lstrip("/"))
    if host.startswith("s3.") or host.startswith("s3-"):
        parts = path.split("/", 1)
        if not parts[0]:
            return None
        bucket = parts[0]
        key = parts[1] if len(parts) > 1 else ""
        return bucket, key
    if ".s3" not in host:
        return None
    bucket = host.split(".s3", 1)[0]
    if not bucket:
        return None
    return bucket, path


def generate_presigned_url(client_method: str, method_parameters: Dict[str, str], expires_in: int) -> str:
    """
    Generate a presigned Amazon S3 URL that can be used to perform an action.

    Firma en la región de AWS_REGION, no en us-east-1.
    """
    bucket = (method_parameters or {}).get("Bucket")
    s3_client = create_s3_client(bucket)
    try:
        url = s3_client.generate_presigned_url(
            ClientMethod=client_method, Params=method_parameters, ExpiresIn=expires_in
        )
    except (ClientError, NoCredentialsError):
        logger.exception("Couldn't get a presigned URL for client method '%s'", client_method)
        raise

    return url


def resign_s3_get_url(url: str, expires_in: int = 3600) -> str:
    """Vuelve a firmar un GET S3 en la región del bucket. Si no es URL S3, la deja igual."""
    parsed = parse_s3_url(url)
    if not parsed:
        return url
    bucket, key = parsed
    if not key:
        return url
    return generate_presigned_url(
        "get_object",
        {"Bucket": bucket, "Key": key},
        expires_in,
    )


def upload_file(bucket_name: str, filepath: str, s3_key: str) -> None:
    """
    Upload a file to an S3 bucket.

    :param bucket_name: Bucket to upload to.
    :param filepath: Path to local file to upload.
    :param s3_key: S3 object key. If not specified then file_name is used.
    """
    s3_bucket = create_s3_resource(bucket_name).Bucket(bucket_name)
    try:
        s3_bucket.upload_file(filepath, s3_key)
    except (ClientError, NoCredentialsError, S3UploadFailedError):
        logger.exception("Error uploading file")
        raise
