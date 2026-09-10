import boto3
from botocore.client import Config
import logging
from botocore.exceptions import ClientError

from cpat_api.modules.administracion.exceptions.custom_exceptions import S3ObjectNotFound, S3ActionsException
from cpat_api.modules.administracion.utils.logger import logger_decorator


@logger_decorator
def get_s3_url(action:str, bucket_name:str, prefix:str, file_name:str):
    s3 = boto3.client('s3', config=Config(signature_version='s3v4'))
    try:
        url = s3.generate_presigned_url(
                ClientMethod=action,
                Params={
                    'Bucket': bucket_name,
                    'Key': f'{prefix}/{file_name}'
                },
                ExpiresIn = 3600
            )
    except ClientError as e:
        logging.info(e)
        raise S3ActionsException("Hubo un problema en la conexion con el servicio de S3.")
    return {'url': [url]}, 200

@logger_decorator
def put_s3_object(csv_data:'bytes' ,bucket_name:str, prefix:str,file_name:str):
    client = boto3.client('s3')
    response = client.put_object(
        Body=csv_data,
        Bucket=bucket_name, 
        Key=f'{prefix}/{file_name}'
    )
    return response


@logger_decorator
def read_s3_object(bucket_name:str, prefix:str,file_name:str):
    s3 = boto3.client('s3')
    file_extension = f'{prefix}/{file_name}'
    try:
        response = s3.get_object(Bucket=bucket_name, Key=file_extension)
    except ClientError as e:
        logging.info(e)
        if e.response['Error']['Code'] == 'NoSuchKey':
            raise S3ObjectNotFound("No se pudo encontrar el objeto en S3.")
        else:
            raise S3ActionsException("Hubo un problema en la conexion con el servicio de S3.")
    else:
        data = response['Body'].read()
        return data