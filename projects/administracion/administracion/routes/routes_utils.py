from flask import jsonify, make_response


def convertir_datos_a_listas(obj):
    """
    converitir conjuntos a listas in a dictionary or a list.
    """
    if isinstance(obj, set):
        return list(obj)
    elif isinstance(obj, dict):
        return {key: convertir_datos_a_listas(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convertir_datos_a_listas(element) for element in obj]
    else:
        return obj

def construir_response(response: dict, status_code: int):
    response = convertir_datos_a_listas(response)
    return make_response(jsonify(response), status_code)