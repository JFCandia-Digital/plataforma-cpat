from datetime import datetime,  timedelta
from datetime import date
import logging
import pytz

logger = logging.getLogger(__name__)

formato_fecha = "%Y-%m-%d %H:%M"

def validate_date(fecha_inicio, fecha_fin):
    """
    Esta función valida los rangos de fechas proporcionados por querystring.
    """
    
    logger.info(f'Funcion de validacion fechas:')

    fecha_inicio = fecha_inicio.strftime(formato_fecha)   
    fecha_fin = fecha_fin.strftime(formato_fecha)   

    logger.info(f'Fecha inicio {fecha_inicio}')
    logger.info(f'Fecha fin {fecha_fin}')     

    # Obtener la fecha y hora actual
    fecha_actual = datetime.now(pytz.timezone('Chile/Continental')).strftime(formato_fecha)    
    logger.info(f'Fecha actual {fecha_actual}') 
    
    if fecha_inicio > fecha_actual:
        return {'message': 'La fecha de inicio no puede ser una fecha futura'}

    if fecha_inicio == fecha_fin:
        return {'message': 'Los rangos de fecha proporcionados no son válidos'}
        
    return True


def increase_date(fecha):
    """
    Esta funcion toma una fecha y le añade 28 dias
    """

    fecha_delta = timedelta(days=28)
    fecha_futura = fecha + fecha_delta
    return fecha_futura

def decrease_date(fecha):
    """
    Esta funcion toma una fecha y le quita 28 dias
    """

    fecha_delta = timedelta(days=28)
    fecha_pasada = fecha - fecha_delta
    return fecha_pasada