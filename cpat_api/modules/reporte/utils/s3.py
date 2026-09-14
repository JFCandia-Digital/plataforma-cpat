import logging
import os
import boto3
from boto3.exceptions import S3UploadFailedError
from botocore.client import Config
from botocore.exceptions import ClientError, NoCredentialsError
from typing import Dict

logger = logging.getLogger(__name__)


def s3_region() -> str:
    """us-west-2 even if Helm left #{AWS_REGION}# unsubstituted (boto defaults to us-east-1)."""
    region = (os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION") or "us-west-2").strip()
    if not region or region.startswith("#{"):
        region = "us-west-2"
    return region


def _s3_config():
    return Config(signature_version="s3v4", s3={"addressing_style": "virtual"})


def create_s3_client():
    return boto3.client("s3", region_name=s3_region(), config=_s3_config())


def create_s3_resource():
    return boto3.resource("s3", region_name=s3_region(), config=_s3_config())


def generate_presigned_url(client_method: str, method_parameters: Dict[str, str], expires_in: int) -> str:
    """
    Generate a presigned Amazon S3 URL that can be used to perform an action.

    :param client_method: The name of the client method that the URL performs.
    :param method_parameters: The parameters of the specified client method.
    :param expires_in: The number of seconds the presigned URL is valid for.
    :return: The presigned URL.
    """
    s3_client = create_s3_client()
    try:
        url = s3_client.generate_presigned_url(
            ClientMethod=client_method,
            Params=method_parameters,
            ExpiresIn=expires_in
        )
    except (ClientError, NoCredentialsError):
        logger.exception("Couldn't get a presigned URL for client method '%s'", client_method)
        raise

    return url


def upload_file(bucket_name: str, filepath: str, s3_key: str) -> None:
    """
    Upload a file to an S3 bucket.

    :param bucket_name: Bucket to upload to.
    :param filepath: Path to local file to upload.
    :param s3_key: S3 object key. If not specified then file_name is used.
    """
    s3_bucket = create_s3_resource().Bucket(bucket_name)
    try:
        s3_bucket.upload_file(filepath, s3_key)
    except (ClientError, NoCredentialsError, S3UploadFailedError):
        logger.exception(f'Error uploading file')
        raise
