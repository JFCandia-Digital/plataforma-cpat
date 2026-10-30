from datetime import datetime
import pytz


def month_number():
    """
    Esta funcion calcula la cantidad de meses que
    debe tener un archivo en base al mes actual.
    """
    month = datetime.now(pytz.timezone('Chile/Continental')).month
    if month == 1:
        return 12
    return month - 1


def generate_date():
    fecha_actual = datetime.now(pytz.timezone('Chile/Continental'))
    if fecha_actual.month == 1:
        return fecha_actual.year - 1
    return fecha_actual.year
