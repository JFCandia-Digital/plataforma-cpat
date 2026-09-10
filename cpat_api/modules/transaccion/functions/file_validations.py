import pandas as pd
import numpy as np
from datetime import date
from datetime import datetime
import pytz
from cpat_api.modules.transaccion.functions import s3_actions
from cpat_api.modules.transaccion.functions.transactions import Transactions
from cpat_api.modules.transaccion.models.errors import NotZipFile
import logging
import io
import os
import zipfile
from tabulate import tabulate
from collections import OrderedDict
from cpat_api.modules.transaccion.functions import generals
from unidecode import unidecode


logger = logging.getLogger(__name__)

def validate_data_types(archivo_excel, oae_id, rut, nombre_archivo):
    """
    Esta funcion valida los tipos de datos de un archivo
    """
    
    BANDERA_BUSQUEDA_NULL = 'CPAT_BUSQUEDA_NULOS'
    PREFIX_CARGAS = 'transacciones/cargas/'
    EXTENSION_XLSX = '.xlsx'
    
    logger.info('Ingresando a la funcion que valida los tipos de datos.')
    logger.info(f'Recibiendo datos: ID institucion: {oae_id} - RUT: {rut} - Nombre archivo: {nombre_archivo}')
       
    fecha_hora_actual = datetime.now(pytz.timezone('Chile/Continental')).strftime("%Y-%m-%d_%H-%M-%S")
    error_log = 'log_' + fecha_hora_actual + '.csv'
    
    # La variable logs corresponde a los errores que se generan en el archivo csv, modal corresponde al pop-up que se levanta en el front
    logs = []
    modal = []
    df = []
    errores = 0
    
    try:
        df = pd.read_excel(io.BytesIO(archivo_excel),engine='openpyxl',skiprows=[0])
        df.index = range(2, len(df) + 2)
    except zipfile.BadZipFile:
        logger.exception(f'El archivo no tiene formato xlsx')
        raise NotZipFile("El archivo no tiene formato xlsx")
    logger.info(df)
    
    columnas = generals.generate_columns()
    logger.info(f'--- La cantidad de columnas es {columnas}')

    df = generals.replace_sin_info(df)
    logger.info(tabulate(df, headers='keys', tablefmt='psql'))      
        
    #### Inicio de la validación del archivo ####
    logs.append('Errores en el archivo:') 
    
    # 1 - Validar cantidad de filas del archivo subido - Filas = df / total_transacciones = bd
    logger.info('--- Validando filas ---')
    filas = len(df)
    transactions = Transactions() 
    cantidad_pa = transactions.count_procedures(oae_id)
    
    if filas != cantidad_pa:
        errores = errores + 1
        logger.info(f'El archivo cargado tiene {filas} filas y debe tener {cantidad_pa}.')
    
    logs, modal, errores = generals.validate_row_quantity(logs,
                                                          modal,
                                                          errores,
                                                          cantidad_pa,
                                                          df,
                                                          oae_id)
    
    # 2 - Validar cantidad de columnas    
    #siempre seran 15 columnas 3 base + 12 generadas por los 12 meses
    iterar = 15
    col = len(df.columns)
    logger.info(f'El archivo tiene {col} columnas y debe tener {iterar} columnas.')
      
    # Headers cabeceras del archivo excel    
    headers=df.columns.values.tolist()
    logger.info(f'Valores de las cabeceras del dataframe {headers} tipo {type(headers)}')
    
    # Columnas que deberia tener el archivo
    logger.info(f'{columnas.keys()} {type(headers)}')
    
    # Comparar si hay columnas en headers (excel) que se añadieron comparando contra la bd
    diferencia_excel_bd = list(set(headers) - set(columnas)) 
    logger.info(f'Columna que se añadió al excel: {diferencia_excel_bd}')
    
    for campo in diferencia_excel_bd:
        logs, modal, errores = generals.validate_added_columns(logs, modal, campo, errores, headers)

    # Comparando si hay columnas que estan en la base de datos pero no están en el excel        
    diferencia_bd_excel = list(set(columnas) - set(headers)) 
    logger.info(f'Columna no coincidente {diferencia_excel_bd}')
    
    for campo in diferencia_bd_excel:
        if campo in columnas:
            logs.append(str(f'Se eliminó la columna {campo} del archivo.'))
            modal.append('Se eliminaron columnas o filas')
            errores = errores + 1
    

    # 3 - Revisar columnas eliminadas y tipo de dato
    
    # Detectar las filas con NaN
    columns_with_nan = df.columns[df.isna().any()].tolist()
    
    # Bandera de vacios (NaN)
    df = df.fillna(-999)
    # Convertir las columnas con NaN a tipo int
    df[columns_with_nan] = df[columns_with_nan].astype(int, errors='ignore')

    # Reemplazar la bandera por la palabra con la cual validaremos en la funcion validate_nulls()
    df[columns_with_nan] = df[columns_with_nan].replace(-999, BANDERA_BUSQUEDA_NULL)
    
    for columna, tipo_dato in columnas.items():
        indices_true = []
        indices_negativos = []
        logger.info(f'Columna {columna} Tipo de dato: {tipo_dato}')
        if columna not in df.columns:
            errores = errores + 1
            continue
        
        results = df[columna].apply(lambda x: not isinstance(x, tipo_dato))
        logger.info(f'Resultado: {results}')
        indices_true.extend(results[results].index.tolist())
        logger.info('indices_true')
        logger.info(indices_true)

    # 4 - Revisar nulos y campos no permitidos
    
        if len(indices_true) != 0:
            errores = errores + 1
            for indice in indices_true:
                valor = df[columna][indice]

                logs, modal = generals.validate_nulls(logs, modal, valor, indice, columna, BANDERA_BUSQUEDA_NULL)

        if columna not in ['codigo_procedimiento', 'nombre_procedimiento', 'canal']:
            serie_negativos = pd.to_numeric(df[columna], errors='coerce') < -1
            indices_negativos.extend(serie_negativos[serie_negativos].index.tolist())

            if len(indices_negativos) != 0:
                errores = errores + 1
                for indice_negativo in indices_negativos:
                    logger.debug(f'Valor negativo en la fila {indice_negativo + 1} para columna {columna}.')
                    logs.append((f'Valor negativo en la fila {indice_negativo + 1} para columna {columna}.'))
                    modal.append('Campos con valores negativos')

    logger.info('Validacion ############')
    logger.info(tabulate(df, headers='keys', tablefmt='psql'))    
    logger.info(f'Cantidad de errores detectados: {errores}')
        
    is_valid = ( errores == 0 )
    serie_log = pd.Series(logs)
    path = f'transacciones/registros/{oae_id}'
        
    # Exportar dataframe a csv
    data = serie_log.to_csv(index=False, header=False)
    logger.info(f'Errores encontrados en el archivo: {data}')
    
    if is_valid:
        response = {'message': ['Formato correcto']}
        logger.info(f'Log del status correcto 200: {response}')
        return response, True
    
    logger.warning(f'Subiendo archivo de errores a S3')
    s3_actions.put_s3_object(data, os.getenv('S3_BUCKET_NAME'), path, error_log)
    logger.info(f'Generando signed url para descarga de errores')
    url = s3_actions.get_s3_url(action='get_object', bucket_name=os.getenv('S3_BUCKET_NAME'), prefix=path, file_name=error_log)       
    response_body = {'message': list(set(modal)), 'url': url }
    logger.info(f'Log del status erroneo 422: {response_body}')
    
    logger.info('Eliminando registro de transaccion, por falla en la validacion')
    transactions.delete_transaction_register(oae_id, rut)
    
    logger.info('Se procede a eliminar el archivo de S3,  por falla en la validacion')
    logger.info(f'El archivo de transacciones: {nombre_archivo} que ha intentado subir el usuario: {rut}, ha sido eliminado, por no pasar la validación de tipos de datos.')
    response = s3_actions.delete_s3_object(bucket_name=os.getenv('S3_BUCKET_NAME'),
                                prefix=PREFIX_CARGAS+str(oae_id),
                                file_name=str(nombre_archivo)+EXTENSION_XLSX)
    
    return response_body, False
