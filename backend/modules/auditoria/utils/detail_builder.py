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

EXCLUDED_FIELDS = {
    "index_alternativa",
    "rut_creador",
    "id",
    "metadata",
    "is_complete",
    "tipo_respuesta_render",
}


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
    except Exception:
        logger.exception("Error al construir detalle de cambio de perfil")
    return detail


def _parse_audit_detalle(raw_detalle) -> list[dict]:
    if isinstance(raw_detalle, list):
        return raw_detalle
    return [raw_detalle] if raw_detalle else []


def _extraer_texto_libre(item: dict) -> str | None:
    if item.get("texto_libre") is not None:
        return item["texto_libre"]
    meta = item.get("metadata")
    if isinstance(meta, str) and meta.strip():
        try:
            meta = json.loads(meta)
        except Exception:
            return None
    if isinstance(meta, dict):
        return meta.get("texto_libre")
    return None


def _build_caracterizacion_detail(audit_record_id: int) -> list:
    try:
        with DbConnector(return_cursor=True) as cursor:
            cursor.execute(
                "SELECT registro_afectado, detalle FROM cpat.auditoria WHERE id = %s",
                (audit_record_id,),
            )
            audit = cursor.fetchone()
            if not audit:
                return []

            items = _parse_audit_detalle(audit["detalle"])
            if not items:
                return []

            q_ids = [i["id_pregunta"] for i in items if i.get("id_pregunta") is not None]
            preguntas = {}
            if q_ids:
                cursor.execute(
                    "SELECT id_pregunta, pregunta, secuencia FROM cpat.preguntas WHERE id_pregunta = ANY(%s)",
                    (q_ids,),
                )
                preguntas = {r["id_pregunta"]: dict(r) for r in cursor.fetchall()}

            respuestas = {}
            proc_id = audit["registro_afectado"]
            if proc_id is not None and q_ids:
                cursor.execute(
                    """
                    SELECT id_pregunta, fecha_actualizacion, id_alternativa
                    FROM cpat.respuestas
                    WHERE id_procedimiento = %s AND id_pregunta = ANY(%s)
                    """,
                    (proc_id, q_ids),
                )
                respuestas = {
                    r["id_pregunta"]: (r["fecha_actualizacion"], r["id_alternativa"]) for r in cursor.fetchall()
                }

            rows = []
            for item in items:
                row = {k: v for k, v in item.items() if k not in EXCLUDED_FIELDS}
                row["respuesta"] = _extraer_texto_libre(item)
                row["id_procedimiento"] = proc_id
                q_id = item.get("id_pregunta")
                preg = preguntas.get(q_id, {})
                fecha, alt_id = respuestas.get(q_id, (None, None))
                row["pregunta"] = preg.get("pregunta")
                if fecha is not None:
                    row["fecha_actualizacion"] = fecha
                row["id_alternativa"] = item.get("id_alternativa") or alt_id
                seq = preg.get("secuencia")
                row["_seq"] = (seq is None, seq or 0)
                rows.append(row)
            rows.sort(key=lambda r: r["_seq"])
            for r in rows:
                r.pop("_seq", None)

            return json.loads(json.dumps(rows, default=str))
    except Exception:
        logger.exception("Error al construir detalle de caracterizacion")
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
    except Exception:
        logger.exception("Error al construir detalle de cambio de estado")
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
    except Exception:
        logger.exception("Error al construir detalle de creacion de usuario")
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

    except Exception:
        logger.exception("Error al construir detalle de actualizacion de periodos")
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

    except Exception:
        logger.exception("Error al construir detalle de creacion de periodos")
        detail = []

    return detail
