import logging
from collections import OrderedDict
from backend.modules.auditoria.utils.db_queries import (
    get_alternative_labels_dict,
    get_questions_dict,
    get_record_raw_data,
    get_institutions_ids_dict,
    get_profile_ids_dict,
    get_estados_dict,
)


logger = logging.getLogger(__name__)


def _build_caracterizacion_detail(audit_record_id: int) -> list:
    """
    Build the detail for the caracterizacion record.

    Returns:
        A dict with the detail of the caracterizacion record

    ## Example
    >>> _build_caracterizacion_detail(1)
    [
        {
            "id_pregunta": 2,
            "pregunta": "Question 1",
            "texto_libre": "text 1",
            "alternativas": [
                {
                    "id_alternativa": 10,
                    "texto": "Ejemplo alternativa 1"
                }
            ]
        },
        {
            "id_pregunta": 3,
            "pregunta": "Question 2",
            "texto_libre": "text 2",
            "alternativas": [
                {
                    "id_alternativa": 11,
                    "texto": "Ejemplo alternativa 2"
                }
            ]
        },
        {
            "id_pregunta": 26,
            "pregunta": "Question 3",
            "texto_libre": "",
            "alternativas": [
                {
                    "id_alternativa": 20,
                    "texto": "Ejemplo alternativa 3"
                },
                {
                    "id_alternativa": 21,
                    "texto": "Ejemplo alternativa 4"
                },
                {
                    "id_alternativa": 22,
                    "texto": "Ejemplo alternativa 5"
                }
            ]
        }
    ]
    """
    logger.info("Construyendo query para detalle de caracterizacion.")

    # Get the raw data for the audit record
    audit_record_raw_data = get_record_raw_data(audit_record_id)
    logger.info(f"Datos crudos de auditoria: {audit_record_raw_data}")

    # Get the alternative labels
    alternative_labels = get_alternative_labels_dict()
    logger.info(f"Labels de alternativas: {alternative_labels}")

    # Get the questions
    questions = get_questions_dict()
    logger.info(f"Preguntas: {questions}")

    # Build the detail
    detail = []

    try:
        for question in audit_record_raw_data:
            question_id = question["id_pregunta"]
            question_text = questions[question_id]
            question_free_text = question["metadata"]["texto_libre"]
            question_alternatives = []

            for alternative_id in question["metadata"]["id_alternativas_escogidas"]:
                alternative_text = alternative_labels[alternative_id]
                question_alternatives.append({"id_alternativa": alternative_id, "texto": alternative_text})

            detail.append(
                OrderedDict(
                    [
                        ("id_pregunta", question_id),
                        ("pregunta", question_text),
                        ("texto_libre", question_free_text),
                        ("alternativas", question_alternatives),
                    ]
                )
            )
    except Exception as e:
        logger.error(f"Error al construir detalle de caracterizacion: {e}")
        detail = []

    return detail


def _build_admin_create_user_detail(audit_record_id: int):
    """
    Build the detail for the admin create user record.
    """

    # Get the raw data for the audit record
    audit_record_raw_data = get_record_raw_data(audit_record_id)
    logger.info(f"Datos crudos de auditoria: {audit_record_raw_data}")
    """
    Example raw data:
    ```
    {
        "apellidos": "Prueba Auditoría 1",
        "correo": "test@mail.io",
        "digito_verificador": "4",
        "estado": true,
        "nombres": "Juan",
        "oae_id": 609,
        "perfil_id": 1,
        "rut": 44444444
    }
    ```
    """

    # Get the Institutions IDs
    institutions_ids = get_institutions_ids_dict()
    logger.info(f"IDs de instituciones: {institutions_ids}")

    # Get the perfil IDs
    profile_ids = get_profile_ids_dict()
    logger.info(f"IDs de perfiles: {profile_ids}")

    # Build the detail
    detail = []

    try:
        detail_dict = OrderedDict(
            [
                ("nombres", audit_record_raw_data["nombres"]),
                ("apellidos", audit_record_raw_data["apellidos"]),
                ("correo", audit_record_raw_data["correo"]),
                ("estado", audit_record_raw_data["estado"]),
                ("perfil", profile_ids.get(audit_record_raw_data["perfil_id"], "")),
                ("institucion", institutions_ids.get(audit_record_raw_data["oae_id"], "")),
            ]
        )
        # Campos para creacion de usuario
        if "rut" in audit_record_raw_data:
            detail_dict["rut"] = audit_record_raw_data["rut"]

        if "digito_verificador" in audit_record_raw_data:
            detail_dict["digito_verificador"] = audit_record_raw_data["digito_verificador"]

        detail.append(detail_dict)
        logger.info(f"Detalle de creacion de usuario: {detail}")
    except Exception as e:
        logger.error(f"Error al construir detalle de creacion de usuario: {e}")
        detail = []

    return detail


def _build_admin_periods_modify_detail(audit_record_id: int):
    """
    Build the detail for the admin periods update record.
    """

    # Get the raw data for the audit record
    audit_record_raw_data = get_record_raw_data(audit_record_id)
    logger.info(f"Datos crudos de auditoria: {audit_record_raw_data}")
    """
    Example raw data:
    ```
    {
        "estado": 4,
        "habilitado": true,
        "oae_id": 129
    }
    ```
    """

    # Get estados dict
    estados_dict = get_estados_dict()

    # Get the Institutions IDs
    institutions_ids = get_institutions_ids_dict()

    # Build the detail
    detail = []

    try:
        detail.append(
            OrderedDict(
                [
                    ("estado", estados_dict.get(audit_record_raw_data["estado"], "")),
                    ("habilitado", audit_record_raw_data["habilitado"]),
                    ("oae_id", institutions_ids.get(audit_record_raw_data["oae_id"], "")),
                ]
            )
        )
        logger.info(f"Detalle de actualizacion de periodos: {detail}")

    except Exception as e:
        logger.error(f"Error al construir detalle de actualizacion de periodos: {e}")
        detail = []

    return detail


def _build_admin_periods_create_detail(audit_record_id: int):
    """
    Build the detail for the admin periods create record.
    """

    # Get the raw data for the audit record
    audit_record_raw_data = get_record_raw_data(audit_record_id)
    logger.info(f"Datos crudos de auditoria: {audit_record_raw_data}")
    """
    Example raw data:
    ```
    {
        "excepcion": false,
        "fecha_fin": "2024-01-02T19:04",
        "fecha_inicio": "2024-01-02T03:04",
        "nombre": "periodo2enero",
        "perfil_cierre": 3,
        "preguntas_deshabilitadas": [
        ],
        "transacciones": true
    }
    ```
    """

    # Get the Perfil IDs
    profile_ids = get_profile_ids_dict()

    # Build the detail
    detail = []

    try:
        detail_dict = OrderedDict(
            [
                ("fecha_fin", audit_record_raw_data["fecha_fin"]),
                ("fecha_inicio", audit_record_raw_data["fecha_inicio"]),
                ("nombre", audit_record_raw_data["nombre"]),
                ("perfil_cierre", profile_ids[audit_record_raw_data["perfil_cierre"]]),
                ("preguntas_deshabilitadas", audit_record_raw_data["preguntas_deshabilitadas"]),
            ]
        )

        excepcion = audit_record_raw_data.get("excepcion")
        if excepcion is not None:
            detail_dict["excepcion"] = excepcion

        transacciones = audit_record_raw_data.get("transacciones")
        if transacciones is not None:
            detail_dict["transacciones"] = transacciones

        logger.info(f"Detalle de creacion de periodos: {detail}")
        detail.append(detail_dict)

    except Exception as e:
        logger.error(f"Error al construir detalle de creacion de periodos: {e}")
        detail = []

    return detail
