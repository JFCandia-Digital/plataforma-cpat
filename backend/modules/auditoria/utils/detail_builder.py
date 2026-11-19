import json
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
from backend.shared.db_connector.connector import DbConnector


def _build_user_profile_change_detail(oae_id: int, perfil_id_anterior: int, perfil_id_nuevo: int) -> dict:
    detail = {
        "oae_id": oae_id,
        "nombre_institucion": None,
        "perfil_id_anterior": perfil_id_anterior,
        "nombre_perfil_anterior": None,
        "perfil_id_nuevo": perfil_id_nuevo,
        "nombre_perfil_nuevo": None,
    }
    query = """
        SELECT
            (SELECT descripcion FROM cpat.instituciones WHERE id = %s) AS nombre_institucion,
            (SELECT etiqueta FROM cpat.perfiles WHERE id = %s) AS nombre_perfil_anterior,
            (SELECT etiqueta FROM cpat.perfiles WHERE id = %s) AS nombre_perfil_nuevo
    """
    try:
        with DbConnector(return_cursor=True) as cursor:
            cursor.execute(query, (oae_id, perfil_id_anterior, perfil_id_nuevo))
            row = cursor.fetchone()
            if row:
                detail.update(dict(row))
    except Exception as e:
        logger.error(f"Error al construir detalle de cambio de perfil: {e}")

    return detail


def _build_caracterizacion_detail(audit_record_id: int) -> list:
    query = """
        SELECT p.pregunta, r.*
        FROM cpat.respuestas r
        JOIN cpat.preguntas p ON p.id_pregunta = r.id_pregunta
        JOIN cpat.auditoria a ON a.registro_afectado = r.id_procedimiento
        WHERE a.id = %s
        ORDER BY p.secuencia
    """
    try:
        with DbConnector(return_cursor=True) as cursor:
            cursor.execute(query, (audit_record_id,))
            rows = cursor.fetchall()
            return json.loads(json.dumps([dict(row) for row in rows], default=str))
    except Exception as e:
        logger.error(f"Error al construir detalle de caracterizacion: {e}")
        return []


def _build_caracterizacion_status_detail(pa_id: int) -> dict:
    query = """
        SELECT
            id as procedimiento_id,
            codigo_procedimiento,
            estado
        FROM cpat.procedimiento_administrativo
        WHERE id = %s
    """
    try:
        with DbConnector(return_cursor=True) as cursor:
            cursor.execute(query, (pa_id,))
            row = cursor.fetchone()
            if row:
                return dict(row)
    except Exception as e:
        logger.error(f"Error al construir detalle de cambio de estado: {e}")
    return {}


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
