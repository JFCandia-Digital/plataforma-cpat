import functools
import logging


def logger_decorator(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        message = f'Ejecutando la funcion "{func.__name__}".'
        if args:
            message = f'Ejecutando el metodo "{func.__name__}" de la clase "{args[0].__class__.__name__}".'
        logging.debug(message)
        for key, value in kwargs.items():
            logging.debug(f'Parametro "{key}", valor: "{value}".')
        result = func(*args, **kwargs)
        logging.debug(f"Valor de retorno: {result}.")
        return result

    return wrapper
