from datetime import datetime
from datetime import date
import pytz
import logging
import io
import os
import pandas as pd
from tabulate import tabulate
from unidecode import unidecode
from cpat_api.modules.transaccion.functions import s3_actions
from .transactions import Transactions

logger = logging.getLogger(__name__)

def generate_body(nombre_archivo, nombre_original, oae_id, rut, periodo_id ):
    """
    Funcion para generar un body para crear una transaccion
    """
    body = {
        'nombre_archivo' : nombre_archivo, 
        'nombre_original': nombre_original,
        'rut': rut,
        'oae' : oae_id,
        'periodo_id': periodo_id
        }
    logger.info(f'Body generado en la funcion : {body}')
    return body

def number_columns():
    """
    Esta funcion calcula la cantidad de columnas que debe tener un archivo en base al mes actual.
    Las columnas base son 3, las demas varian dependiendo del mes en curso.
    Si el mes es enero, se deben cargar los 12 meses del año anterior.
    """
    #Día actual
    today = date.today()
    if today.month == 1:
        return (12 + 3)
    else:
        return (today.month -1) + 3

def number_months():
    """
    Esta funcion calcula la cantidad de meses que debe tener un archivo en base al mes actual.
    """
    #Día actual
    today = date.today()
    if today.month == 1:
        return 12
    else:
        return today.month -1


def generate_columns():   
    """
    Esta funcion genera las columnas que debe tener el archivo
    """
    #Siempre seran 15 columnas a menos que se soliciten cambios 3 base + 12 del mes a mes de 1 año
    dynamic_value = 15
    logger.info(f'Cantidad de columnas : {dynamic_value}')
    contador = 0
    columnas = {}
    transacciones = Transactions()
    meses_ordenados_nombre = transacciones.genera_meses_ordenados_transacciones(tipo='nombre')
    meses_ordenados = {item: int for item in meses_ordenados_nombre}
    all_columnas = {'codigo_procedimiento': str, 'nombre_procedimiento': str, 'canal': str} | meses_ordenados
    
    for clave, valor in all_columnas.items():
        if contador == dynamic_value:
            break    
        # Realizar operaciones con la clave y el valor
        logger.info(f"Clave: {clave}, Valor: {valor}")
        columnas[clave] = valor
        contador = contador + 1
    return columnas

def generate_months():   
    """
    Esta funcion genera los meses que debe tener el archivo
    """ 
    dynamic_value = number_months()
    logger.info(f'Cantidad de meses : {dynamic_value}')
    contador = 0
    meses = {}
    all_meses = {
    'enero': int, 'febrero': int, 'marzo': int,
    'abril': int, 'mayo': int, 'junio': int, 
    'julio':  int, 'agosto': int, 'septiembre': int, 
    'octubre': int, 'noviembre': int, 'diciembre': int } 
    
    for clave, valor in all_meses.items():
        if contador == dynamic_value:
            break    
        # Realizar operaciones con la clave y el valor
        logger.info(f"Clave: {clave}, Valor: {valor}")
        meses[clave] = valor
        contador = contador + 1
    return meses


def generate_date():
    # Obtener la fecha y hora actual
    fecha_actual = datetime.now(pytz.timezone('Chile/Continental'))
    
    #   Obtener el año actual
    current_year = fecha_actual.year
    
    # Obtener el mes actual
    current_month = fecha_actual.month
    
    if current_month == 1:
        year = current_year - 1
        return year
    else:
        return current_year


def replace_sin_info(df):
    texto_a_buscar = '[sS][iI][nN] [iI][nN][fF][oO][rR][mM][aA][cC][iI][óoO][nN]'
    valor_reemplazo = -1
    df = df.replace(to_replace=[texto_a_buscar, texto_a_buscar.lower(), texto_a_buscar.upper(), texto_a_buscar.capitalize()], value=valor_reemplazo, inplace=False, regex=True)
    return df


def validate_nulls(logs, modal, valor, indice, columna, BANDERA_BUSQUEDA_NULL):
    """
    Funcion para validar si hay datos nulos y/o no permitidos en un dataframe
    """
    if valor == BANDERA_BUSQUEDA_NULL:
        logger.debug(f'Valor nulo en la fila {indice + 1} para columna {columna}.')
        logs.append((f'Valor nulo en la fila {indice + 1} para columna {columna}.'))
        modal.append('Campos en blanco')
       
    else:
        logger.debug(f'Valor {valor} no permitido en la fila {indice + 1} para columna {columna}.')
        logs.append((f'Valor {valor} no permitido en la fila {indice + 1} para columna {columna}.'))
        modal.append('Campos no permitidos')
    
    if columna == 'codigo_procedimiento' and pd.isna(valor):
        logger.debug(f'Codigo de procedimiento no encontrado en la fila: {indice + 1}.')
        logs.append((f'Codigo de procedimiento no encontrado en la fila: {indice + 1}.'))
        modal.append('Codigo de tramite no encontrado')

    return logs, modal


def validate_added_columns(logs, modal, campo, errores, headers):
    if campo in headers:
            logs.append(str(f'Se agregó la columna {campo} la cual no está permitida.'))
            modal.append('Se añadieron columnas o filas')
            errores = errores + 1
    
    return logs, modal, errores

def validate_row_quantity(logs, modal, errores, cantidad_pa, df, oae_id):
    """
    Funcion para validar la cantidad de filas que tiene el dataframe
    """

    if cantidad_pa != 0:
        left, right = validate_rows(df, oae_id)
        if not left.empty:
            modal.append(f'Se eliminaron columnas o filas')
            for value in left['codigo_procedimiento']:
                logs.append(f'Se eliminó o modificó el siguiente procedimiento administrativo del archivo: {value}')  
            errores = errores + 1                                    
        if not right.empty:
            modal.append('Se añadieron columnas o filas')
            for value in right['codigo_procedimiento']:
                logs.append(f'Se añadió el siguiente procedimiento administrativo al archivo: {value}') 
            errores = errores + 1
    else:
        modal.append('Se modificaron columnas o filas')
        logs.append(f'Se añadieron filas al archivo')
    return logs, modal, errores

def validate_rows(df, oae_id:int):
    """
    Función que valida las filas entre la bd y el archivo excel
    """
    logger.info('Funcion que compara las filas')
    
    transactions = Transactions()
        
    columns_bd = transactions.find_procedures(oae_id)
    columns_df = df[['codigo_procedimiento', 'nombre_procedimiento', 'canal']]
    logger.info('Comparando base datos')
    logger.info(tabulate(columns_bd, headers='keys', tablefmt='psql'))
    
    logger.info('Contra el dataframe')
    logger.info(tabulate(columns_df, headers='keys', tablefmt='psql'))
    
    try:
        merged = columns_bd.merge(columns_df, indicator=True, how='outer')
        logger.info(f'Merged: {merged}' )
        left_only = merged.loc[merged['_merge'] == 'left_only']
        right_only = merged.loc[merged['_merge'] == 'right_only']
        logger.info(f'Base de datos: {left_only}')
        logger.info(f'Excel : {right_only}')
        # Verificar si hay filas que esten solo en la bd(left) y no en el excel(right)
    
        if not left_only.empty:
            left_only = left_only.drop(columns='_merge')
            logger.info("Se eliminaron filas al archivo excel.") 
            left = left_only
        else:
            left = pd.DataFrame    
    
        if not right_only.empty:
            right_only = right_only.drop(columns='_merge')
            logger.info("Se añadieron filas al archivo excel.")
            logger.info(right_only)
            right = right_only
        else:
            right = pd.DataFrame 
    except Exception as e:  
        logger.info(f'Error al realizar cruce de datos, {e}')   
        raise
    
    return left, right
