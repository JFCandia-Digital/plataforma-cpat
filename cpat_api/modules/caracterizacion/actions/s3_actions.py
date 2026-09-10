import boto3
from botocore.client import Config
import logging
import os
from botocore.exceptions import ClientError

# Función que genera una presigned url para descarga y carga de archivos
def get_s3_url(action:str, bucket_name:str, prefix:str, file_name:str, region_name:str):
    logging.debug('Entering "get_s3_url" function.')
    logging.debug(f'Param "action" value: {action}')
    logging.debug(f'Param "bucket_name" value: {bucket_name}')
    logging.debug(f'Param "prefix" value: {prefix}')
    logging.debug(f'Param "file_name" value: {file_name}')
    s3 = boto3.client('s3', 
                      config=Config(signature_version='s3v4'),
                      region_name=region_name)
    try: 
        url = s3.generate_presigned_url(
                ClientMethod=action,
                Params={
                    'Bucket': bucket_name,
                    'Key': f'{prefix}/{file_name}'
                }, 
                ExpiresIn = 3600
            )
    except ClientError:
        logging.exception(
            f"No se pudo obtener un url prefirmada para el Bucket:{bucket_name}, 'Key':{file_name}" )
        raise
    return url

# Función que sube un objeto a un bucket
def put_s3_object(json_data:b'bytes' ,bucket_name:str, prefix:str,file_name:str, region_name:str):
    logging.info('Entering "put_s3_object" function.')
    logging.debug(f'Param "bucket_name" value: {bucket_name}')
    logging.debug(f'Param "prefix" value: {prefix}')    
    logging.debug(f'Param "file_name" value: {file_name}')
    client = boto3.client('s3', region_name=region_name)
    response = client.put_object(
        Body=json_data,
        Bucket=bucket_name, 
        Key=f'{prefix}/{file_name}'
    )
    return response

