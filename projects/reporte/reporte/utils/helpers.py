import json
from typing import Dict, List, Union
import logging
import os
import requests
from collections import OrderedDict
from datetime import datetime
from openpyxl import load_workbook
from requests.exceptions import RequestException
from typing import Dict, Iterable, Iterator
from zoneinfo import ZoneInfo
from config.common import BaseConfig
from utils.queries import get_alternative_labels, get_alternative_labels_dict
import uuid
logger = logging.getLogger(__name__)


def build_report_filepath(filename: str, fmt: str) -> str:
    """
    Build a filepath with the given filename and format.

    :param filename: The name of the file.
    :param fmt: The format of the file.
    :return: The filepath.
    """
    '''
        timestamp = datetime.now(ZoneInfo(BaseConfig.TIME_ZONE)).strftime('%Y%m%d%H%M%S')
        '''
    uuid_str = str(uuid.uuid4())
    date_now = datetime.now(ZoneInfo(BaseConfig.TIME_ZONE))
    timestamp = date_now.strftime('%Y%m%d%H%M%S') + f'{date_now.microsecond // 1000:03d}_' + uuid_str[0:8]
    filepath = f'reports/{filename} {timestamp}.{fmt}'
    return sanitize_filename(filepath)

def ruta_archivo_zipindicadores(codigo_seguimiento: str, fmt: str) -> str:
    date_now = datetime.now(ZoneInfo(BaseConfig.TIME_ZONE))
    anio = date_now.year
    filepath = f'reports/{codigo_seguimiento}_Reporte_ITD_{anio}.{fmt}'
    return sanitize_filename(filepath)

def ruta_archivo_zip(nombre: str, fmt: str) -> str:
    date_now = datetime.now(ZoneInfo(BaseConfig.TIME_ZONE))
    anio = date_now.year
    filepath = f'reports/{nombre}.{fmt}'
    return sanitize_filename(filepath)

def ruta_archivo_indicadores(codigo_seguimiento: str, fmt: str) -> str:
    uuid_str = str(uuid.uuid4())
    date_now = datetime.now(ZoneInfo(BaseConfig.TIME_ZONE))
    anio = date_now.year
    filepath = f'reports/{codigo_seguimiento}_Reporte_ITD_{anio}_{uuid_str}.{fmt}'
    return sanitize_filename(filepath)


def ruta_archivo_brechas(codigo_seguimiento: str, fecha, fmt: str) -> str:
    uuid_str = str(uuid.uuid4())
    filepath = f'reports/{codigo_seguimiento}_DIAGNOSTICO_CPAT_{fecha}_{uuid_str[0:8]}.{fmt}'
    return sanitize_filename(filepath)

def clean_temporary(fp: str) -> None:
    """
    Remove a temporary file.

    :param fp: The filepath to remove.
    :return: None
    """
    tmp_dir = BaseConfig.TMP_DIR
    if os.path.exists(f'{tmp_dir}/{fp}'):
        os.remove(f'{tmp_dir}/{fp}')


def get_current_year() -> int:
    return datetime.utcnow().year


def generate_report_columns_from_template(fp: str, sheet_name: str, header_index=1) -> Iterator[str]:
    """
    Generate a list of columns from a given report template.

    :param fp: The filepath of the report template.
    :param sheet_name: The name of the sheet to read.
    :param header_index: The index of the header row.
    """
    workbook = load_workbook(fp)
    sheet = workbook[sheet_name]
    for cell in sheet[header_index]:
        if cell.value is not None:
            yield cell.value

    workbook.close()


def period_transactions_enabled(oae_id: int) -> bool:
    """
    Check if period transactions are enabled.

    :param oae_id: The OAE to check period.
    :return: True if period transactions are enabled, False otherwise.
    """
    url = BaseConfig.PERIODS_SRV_URL
    query_parameters = {
        'modulo': 'transacciones',
        'oae_id': oae_id
    }
    try:
        return True
        response = requests.get(url, params=query_parameters)
        response.raise_for_status()
    except RequestException:
        logger.exception('Error while checking period transactions.')
        return False

    return response.json().get('transacciones', False)


def rejoin_sql_by_clause(query: str, clause: str, extra: str) -> str:
    """
    Rejoin a SQL query by a given clause and extra.

    :param query: The query to rejoin.
    :param clause: The clause to rejoin.
    :param extra: The extra to rejoin.
    :return: The rejoin query.
    """
    split_query = query.split(clause, 1)
    if len(split_query) == 1:
        return query

    return f'{split_query[0]}{clause} {extra} {split_query[1]}'


def sanitize_filename(filename: str) -> str:
    """
    Sanitize a filename. Replace spaces with underscores.

    :param filename: The filename to sanitize.
    :return: The sanitized filename.
    """
    return filename.replace(' ', '_')


def process_new_pregunta_id(pregunta_id, texto_libre_value, id_alternativas_escogidas, id_pregunta_multiple_columns, consolidated_data, repeated_questions):
    if id_pregunta_multiple_columns and pregunta_id in id_pregunta_multiple_columns:
        consolidated_data[pregunta_id] = {1: texto_libre_value if texto_libre_value != '' else ', '.join(map(str, id_alternativas_escogidas))}
        repeated_questions[pregunta_id] = 2
    else:
        consolidated_data[pregunta_id] = [texto_libre_value] if texto_libre_value != '' else id_alternativas_escogidas

def process_existing_pregunta_id(pregunta_id, texto_libre_value, id_alternativas_escogidas, id_pregunta_multiple_columns, consolidated_data, repeated_questions):
    if pregunta_id in id_pregunta_multiple_columns:
        suffix = repeated_questions[pregunta_id]
        consolidated_data[pregunta_id][suffix] = texto_libre_value if texto_libre_value != '' else ', '.join(map(str, id_alternativas_escogidas))
        repeated_questions[pregunta_id] += 1
    else:
        consolidated_data[pregunta_id].append(texto_libre_value)


def process_entry(entry, questions_labels, id_pregunta_multiple_columns, consolidated_data, repeated_questions):
    pregunta_id = entry['id_pregunta']
    label = questions_labels.get(pregunta_id, f"Pregunta {pregunta_id}")

    if label:
        metadata_json = entry.get('metadata')
        if metadata_json:
            metadata = json.loads(metadata_json)
            texto_libre_value = metadata.get('texto_libre')
            id_alternativas_escogidas = metadata.get('id_alternativas_escogidas', [])

            if pregunta_id not in consolidated_data:
                process_new_pregunta_id(pregunta_id, texto_libre_value, id_alternativas_escogidas, id_pregunta_multiple_columns, consolidated_data, repeated_questions)

            else:
                process_existing_pregunta_id(pregunta_id, texto_libre_value, id_alternativas_escogidas, id_pregunta_multiple_columns, consolidated_data, repeated_questions)


def process_multiple_columns(label, values, alternative_labels, final_output):
    """
    Process the values for a given question ID that has multiple columns.

    Args:
        label (str): The label of the question.
        values (dict): A dictionary containing the values for each column.
        alternative_labels (dict): A dictionary mapping alternative values to their labels.

    Returns:
        None
    """
    sorted_suffixes = sorted(values.keys())
    for suffix in sorted_suffixes:
        final_label = f'{label}_{suffix}'
        value = values[suffix]
        value_formatted = value.split("||")[0]
        value_formatted = int(value_formatted) if value_formatted.isnumeric() else value_formatted
        final_value = alternative_labels.get(value_formatted, value_formatted)
        final_output[final_label] = final_value


def process_single_column(label, values, alternative_labels, final_output):
    """
    Process the values for a given question ID that has a single column.

    Args:
        label (str): The label of the question.
        values (list): A list containing the values for the column.
        alternative_labels (dict): A dictionary mapping alternative values to their labels.

    Returns:
        None
    """
    values_cleaned = [str(item).split("||")[0] if not isinstance(item, int) else item for item in values]
    values_lookup = [alternative_labels.get(item, str(item)) for item in values_cleaned]
    final_value = ', '.join(filter(None, values_lookup))
    final_output[label] = final_value


def process_values(pregunta_id, questions_labels, id_pregunta_multiple_columns, consolidated_data, alternative_labels, final_output):
    """
    Process the values for a given question ID and update the final output dictionary.

    Args:
        pregunta_id (int): The ID of the question.
        questions_labels (dict): A dictionary mapping question IDs to their labels.
        id_pregunta_multiple_columns (list): A list of question IDs that have multiple columns.
        consolidated_data (dict): A dictionary containing consolidated data for all questions.
        alternative_labels (dict): A dictionary mapping alternative values to their labels.
        final_output (dict): The final output dictionary to be updated.

    Returns:
        None
    """
    values = consolidated_data.get(pregunta_id)
    label = questions_labels.get(pregunta_id, f"Pregunta {pregunta_id}")

    if label and values:
        if pregunta_id in id_pregunta_multiple_columns:
            process_multiple_columns(label, values, alternative_labels, final_output)
        else:
            process_single_column(label, values, alternative_labels, final_output)
    else:
        final_output[label] = ''


def sanitize_procedure_form(
    grouped_procedures: Dict[int, List[Dict[str, Union[int, None, str]]]],
    questions_labels: Dict[int, str],
    alternative_labels: Dict[int, str],
    id_pregunta_multiple_columns: List[int]
    ) -> Dict[int, Dict[str, Union[str, Dict[int, str]]]]:
    """
    Consolidates information from the provided grouped_procedures into a structured output for each form.

    Args:
        grouped_procedures (Dict[int, List[Dict[str, Union[int, None, str]]]]):
            A dictionary where the key is the Form ID and the value is a list of dictionaries representing answers.
            Each answer dictionary should have keys like 'ID', 'id_pregunta', 'id_alternativa', 'metadata'.
        questions_labels (Dict[int, str]):
            A dictionary where the key is the pregunta_id and the value is the label of the question.
        alternative_labels (Dict[int, str]):
            A dictionary where the key is the alternative_id and the value is the label of the alternative.
        id_pregunta_multiple_columns (List[int]):
            A list containing pregunta_id values for which multiple columns should be created if duplicated.

    Returns:
        Dict[int, Dict[str, Union[str, Dict[int, str]]]]:
            A dictionary where the key is the Form ID and the value is another dictionary with keys corresponding to
            question labels and values as either:
            - A string representing the consolidated value if there is no duplication or if not listed in
              id_pregunta_multiple_columns.
            - A nested dictionary with keys as suffixed question labels and values as strings
              representing consolidated values if there are duplications and listed in id_pregunta_multiple_columns.

    Example:
        >>> grouped_procedures = {
        ...     2: [{'ID': 2, 'id_pregunta': 2, 'id_alternativa': None, 'metadata': '{"id_alternativas_escogidas": [], "texto_libre": "Prueba duplicaciu00f3n"}'},
        ...         {'ID': 2, 'id_pregunta': 3, 'id_alternativa': None, 'metadata': '{"id_alternativas_escogidas": [], "texto_libre": "Second q n3"}'},
        ...         {'ID': 2, 'id_pregunta': 3, 'id_alternativa': None, 'metadata': '{"id_alternativas_escogidas": [], "texto_libre": "Second q n3 repeated"}'}],
        ...     4: [{'ID': 4, 'id_pregunta': 2, 'id_alternativa': None, 'metadata': '{"id_alternativas_escogidas": [], "texto_libre": "prueba-duplicado 1"}'},
        ...         {'ID': 4, 'id_pregunta': 2, 'id_alternativa': None, 'metadata': '{"id_alternativas_escogidas": [], "texto_libre": "prueba-duplicado 2"}'}]
        ...     # ... (more forms)
        ... }
        >>> questions_labels = {2: 'pregunta 2', 3: 'pregunta 3'}
        >>> alternative_labels = {1: "label alternative 1", 2: "label alternative 2",
        ...                       3: "label alternative 3", 4: "label alternative 4", 5: "label alternative 5"}
        >>> id_pregunta_multiple_columns = [3]
        >>> result = consolidate_form_data(grouped_procedures, questions_labels, alternative_labels, id_pregunta_multiple_columns)
        >>> print(result)
        {2: {'pregunta 2': 'Prueba duplicaciu00f3n',
          'pregunta 3_1': 'Second q n3', 'pregunta 3_2': 'Second q n3 repeated'},
         4: {'pregunta 2': 'prueba-duplicado 1, prueba-duplicado 2'}}
    """
    # logger.info('Consolidating form data in sanitize_procedure_form()...')

    pregunta_ids_order_base = questions_labels.keys()
    # logger.info(f'pregunta_ids_order_base: {pregunta_ids_order_base}')

    consolidated_data_per_form = OrderedDict()

    for form_id, form_data in grouped_procedures.items():
        consolidated_data = {}
        repeated_questions = {}

        for entry in form_data:
            process_entry(entry, questions_labels, id_pregunta_multiple_columns, consolidated_data, repeated_questions)

        final_output = {}
        for pregunta_id in pregunta_ids_order_base:
            process_values(pregunta_id, questions_labels, id_pregunta_multiple_columns, consolidated_data, alternative_labels, final_output)

        consolidated_data_per_form[form_id] = final_output

    return consolidated_data_per_form





def reorder_procedures_columns(dictionary):
    """
    Orders the keys of a nested dictionary based on specific criteria.

    Args:
        dictionary (dict): The input dictionary to be ordered.

    Returns:
        dict: The ordered dictionary.

    Raises:
        None

    Note:
        This function orders keys with numerical suffixes in ascending order.
        It recursively applies the ordering to nested dictionaries.
        Non-suffixed keys are placed as they are without changes.
    """
    ordered_dict = {}

    try:
        # Separating non-suffixed keys
        non_suffixed_keys = [key for key in dictionary.keys() if not isinstance(key, int) and "_" not in key]
        non_suffixed_keys.sort()

        for key in non_suffixed_keys:
            ordered_dict[key] = dictionary[key]

        # Separating suffixed keys
        suffixed_keys = [key for key in dictionary.keys() if isinstance(key, str) and "_" in key]
        suffixed_keys.sort(key=lambda x: int(x.split('_')[-1]))

        for key in suffixed_keys:
            ordered_dict[key] = dictionary[key]

        # Recursively apply to nested dictionaries
        for key, value in dictionary.items():
            if isinstance(value, dict):
                ordered_dict[key] = reorder_procedures_columns(value)
            
    except TypeError as e:
        logger.exception(f'Error while reordering procedures columns: {e}')
        return None
    
    except Exception as e:
        logger.exception(f'Error while reordering procedures columns: {e}')
        return None

    return ordered_dict
