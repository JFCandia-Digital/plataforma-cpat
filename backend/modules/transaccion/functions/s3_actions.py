import boto3
from botocore.client import Config
import logging
import os
from botocore.exceptions import ClientError
import pandas as pd
import io
import json
from unidecode import unidecode
from backend.modules.transaccion.functions import generals
from backend.modules.transaccion.models.errors import S3ObjectNotFound
from backend.modules.transaccion.functions.transactions import Transactions

logger = logging.getLogger(__name__)


def _s3_region():
    region = (os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION") or "us-west-2").strip()
    if not region or region.startswith("#{"):
        region = "us-west-2"
    return region


def _s3_client():
    return boto3.client(
        "s3",
        region_name=_s3_region(),
        config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}),
    )


class S3ActionsException(Exception):
    logger.info(f"Excepcion {Exception}")


# Función que genera una presigned url para descarga y carga de archivos
def get_s3_url(action: str, bucket_name: str, prefix: str, file_name: str):
    logger.info(f'Entering "get_s3_url" function.')
    logger.info(f'Param "action" value: {action}')
    logger.info(f'Param "bucket_name" value: {bucket_name}')
    logger.info(f'Param "prefix" value: {prefix}')
    logger.info(f'Param "file_name" value: {file_name}')
    s3 = _s3_client()
    try:
        url = s3.generate_presigned_url(
            ClientMethod=action, Params={"Bucket": bucket_name, "Key": f"{prefix}/{file_name}"}, ExpiresIn=3600
        )
    except ClientError:
        logger.exception(
            f"No se pudo obtener un url prefirmada para el Bucket:{os.getenv('S3_BUCKET_NAME')}, 'Key':{file_name}"
        )
        raise S3ObjectNotFound(
            f"No se pudo obtener un url prefirmada para el Bucket:{os.getenv('S3_BUCKET_NAME')}, 'Key':{file_name}"
        )
    return url


# Diagnóstico: consulta el bucket en S3 y registra lo que responde, comparando la región
# real del bucket con la región con que se firman las URLs. No interrumpe el flujo.
def diagnostico_bucket(bucket_name: str):
    region_firma = _s3_region()
    try:
        response = _s3_client().head_bucket(Bucket=bucket_name)
        meta = response.get("ResponseMetadata", {})
        logger.info(
            f"S3 head_bucket OK: bucket={bucket_name} status={meta.get('HTTPStatusCode')} "
            f"region_bucket={meta.get('HTTPHeaders', {}).get('x-amz-bucket-region')} region_firma={region_firma}"
        )
    except ClientError as e:
        meta = e.response.get("ResponseMetadata", {})
        logger.exception(
            f"S3 head_bucket falló: bucket={bucket_name} status={meta.get('HTTPStatusCode')} "
            f"code={e.response.get('Error', {}).get('Code')} message={e.response.get('Error', {}).get('Message')} "
            f"region_bucket={meta.get('HTTPHeaders', {}).get('x-amz-bucket-region')} region_firma={region_firma}"
        )
    except Exception:
        logger.exception(f"S3 head_bucket error inesperado: bucket={bucket_name} region_firma={region_firma}")


# Función que sube un objeto a un bucket
def put_s3_object(csv_data: b"bytes", bucket_name: str, prefix: str, file_name: str):
    logger.info(f'Entering "put_s3_object" function.')
    logger.info(f'Param "bucket_name" value: {bucket_name}')
    logger.info(f'Param "prefix" value: {prefix}')
    logger.info(f'Param "file_name" value: {file_name}')
    client = _s3_client()
    response = client.put_object(Body=csv_data, Bucket=bucket_name, Key=f"{prefix}/{file_name}")
    return response


def read_s3_object(bucket_name: str, prefix: str, file_name: str):
    logger.info("Ingresando a la funcion que lee el archivo xlsx de S3")
    logger.info(f"Variables recibidas: {bucket_name} {prefix} {file_name}")

    s3 = _s3_client()
    file_extension = f"{prefix}/{file_name}"

    try:
        response = s3.get_object(Bucket=bucket_name, Key=file_extension)
        content_type = response["ContentType"]
        logger.info(f"Tipo de archivo: {response['ContentType']}")

        if (
            content_type == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            or file_name.lower().endswith(".xlsx")
        ):
            logger.info("El objeto existe en S3 y tiene formato xlsx")
            excel = response["Body"].read()
            logger.info(type(excel))
            return {"content": excel, "xlsx_valid": 0}

    except ClientError as e:
        if e.response["Error"]["Code"] == "NoSuchKey":
            logger.info(f"No se pudo encontrar el objeto desde S3")
            raise S3ObjectNotFound("No se pudo encontrar el objeto en S3")
        else:
            raise S3ActionsException(e)


def delete_s3_object(bucket_name, prefix, file_name):
    logger.info("Ingresando a la funcion que elimina un archivo xlsx de S3")
    logger.info(f"Variables recibidas: {bucket_name} {prefix} {file_name}")
    try:
        client = _s3_client()
        client.delete_object(Bucket=bucket_name, Key=f"{prefix}/{file_name}")
        return True
    except ClientError as e:
        raise S3ActionsException(e)


def extract_transactions_file(archivo_excel):

    logger.info(f"Ingresando a la función que modifica el dataframe para poder almacenarlo en BD")
    df = pd.read_excel(io.BytesIO(archivo_excel), engine="openpyxl", skiprows=[0])
    data_df = df.copy()
    transacciones = Transactions()
    meses_ordenados = transacciones.genera_meses_ordenados_transacciones(tipo="nombre")

    # Modificacion de la estructura del dataframe
    data_df = data_df.melt(
        id_vars=["codigo_procedimiento", "nombre_procedimiento", "canal"],
        value_vars=meses_ordenados,
        var_name="mes",
        value_name="cantidad",
    )

    data_df[["mes", "anio"]] = data_df["mes"].str.split("_", expand=True)

    meses = {
        "enero": 1,
        "febrero": 2,
        "marzo": 3,
        "abril": 4,
        "mayo": 5,
        "junio": 6,
        "julio": 7,
        "agosto": 8,
        "septiembre": 9,
        "octubre": 10,
        "noviembre": 11,
        "diciembre": 12,
    }

    canales = {
        "Canal digital": 1,  # 27-98
        "Canal presencial": 2,  # 27-99
        "Canal telefónico": 3,  # 27-100
        "Módulos de autoatención": 4,  # 27-101
    }

    # -1 es equivalente a sin información
    logger.info(f"Reemplazando datos sin informacion:")
    data_df = generals.replace_sin_info(data_df)

    logger.info(f"Reemplazando los meses:")
    data_df["mes"] = data_df["mes"].replace(meses, regex=True)
    data_df["canal"] = data_df["canal"].replace(canales, regex=True)

    return data_df
