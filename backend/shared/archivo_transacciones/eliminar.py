"""Lo mismo que DELETE /transacciones/archivo (transaccion/routes/transaccion.py),
llamable sin HTTP. Port de valida_perfil, valida_permisos, check_query_oae,
select_transaction_register y delete_archivo_transaccion."""

import logging
import os
from pypika import PostgreSQLQuery as Query, Schema
from backend.shared.periodos import estado_periodo_actual

logger = logging.getLogger(__name__)

cpat = Schema("cpat")
archivo_transacciones = cpat.archivo_transacciones
usuarios_instituciones_perfiles = cpat.usuarios_instituciones_perfiles
accesos = cpat.accesos
instituciones = cpat.instituciones

MODULO_TRANSACCIONES = 5
PERFIL_ADMIN = 1
PERFIL_INVITADO_MINISTERIAL = 7
# Pueden borrar el archivo de cualquier oae; el Invitado Ministerial, su ministerio y sus hijas;
# el resto solo el de su oae (header).
PERFILES_CUALQUIER_OAE = (1, 6)
PERFILES_SU_OAE = (2, 3, 4, 5, 8)
PREFIX_CARGAS = "transacciones/cargas/"
EXTENSION_XLSX = ".xlsx"

ERROR_PERFIL = "El perfil proporcionado no coincide con el RUT"
ERROR_PERMISOS = "No cuenta con los permisos para realizar esta acción"
PERIODOS_NO_DISPONIBLE_EXCEP = "Servicio periodos no disponible, por excepción no esperada"
PERIODOS_NO_DISPONIBLE = "Servicio periodos no disponible"
FUERA_PERIODO = "Fuera del periodo definido"


def _s3_client():
    """Mismo cliente que transaccion/functions/s3_actions.py."""
    import boto3
    from botocore.client import Config

    region = (os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION") or "us-west-2").strip()
    if not region or region.startswith("#{"):
        region = "us-west-2"
    return boto3.client(
        "s3",
        region_name=region,
        config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}),
    )


def perfil_valido(cursor, rut, oae_id, perfil) -> bool:
    if perfil == PERFIL_ADMIN:
        return True
    uip = usuarios_instituciones_perfiles
    cursor.execute(
        Query.from_(uip)
        .select(uip.perfil_id)
        .where((uip.rut == rut) & (uip.oae_id == oae_id) & (uip.perfil_id == perfil))
        .get_sql()
    )
    return bool(cursor.fetchall())


def puede_borrar(cursor, perfil) -> bool:
    cursor.execute(
        Query.from_(accesos)
        .select(accesos.borrar)
        .where((accesos.modulo_id == MODULO_TRANSACCIONES) & (accesos.perfil_id == perfil))
        .get_sql()
    )
    filas = cursor.fetchall()
    return bool(filas) and filas[0]["borrar"] is True


def es_institucion_hija(cursor, oae_id, padre) -> bool:
    cursor.execute(
        Query.from_(instituciones)
        .select(instituciones.id)
        .where((instituciones.id == oae_id) & (instituciones.padre == padre))
        .get_sql()
    )
    return bool(cursor.fetchall())


def oae_permitida(oae_header, oae_query, perfil, cursor=None):
    """
    oae sobre la que puede actuar el perfil, o None si no puede.
    El Invitado Ministerial actúa sobre su ministerio (header oae) y sus instituciones hijas;
    sin cursor no se puede comprobar el parentesco y solo se acepta su propia oae.
    """
    if perfil in PERFILES_CUALQUIER_OAE:
        return oae_query
    if perfil == PERFIL_INVITADO_MINISTERIAL:
        if oae_query == oae_header:
            return oae_query
        if cursor is not None and es_institucion_hija(cursor, oae_query, oae_header):
            return oae_query
        return None
    if perfil in PERFILES_SU_OAE and oae_header == oae_query:
        return oae_header
    return None


def nombre_archivo(cursor, oae_id):
    cursor.execute(
        Query.from_(archivo_transacciones)
        .select(archivo_transacciones.nombre_archivo)
        .where(archivo_transacciones.oae == oae_id)
        .get_sql()
    )
    filas = cursor.fetchall()
    return filas[0]["nombre_archivo"] if filas else None


def borrar_archivo(cursor, oae_id, rut, nombre=None, s3=None) -> bool:
    """
    Borra el registro de archivo_transacciones y el .xlsx en S3, sin validar permisos.
    False si la oae no tiene archivo. Errores de BD/S3 se loguean y no se propagan
    (igual que delete_archivo_transaccion).
    """
    nombre = nombre or nombre_archivo(cursor, oae_id)
    if not nombre:
        logger.info(f"No hay archivo de transacciones asociado a la oae {oae_id}")
        return False
    logger.info(f"El usuario {rut} elimina el archivo de transacciones {nombre} de la oae {oae_id}")
    try:
        cursor.execute(Query.from_(archivo_transacciones).delete().where(archivo_transacciones.oae == oae_id).get_sql())
        (s3 or _s3_client()).delete_object(
            Bucket=os.getenv("S3_BUCKET_NAME"),
            Key=f"{PREFIX_CARGAS}{oae_id}/{nombre}{EXTENSION_XLSX}",
        )
    except Exception:
        logger.exception("Error al eliminar el archivo de transacciones")
    return True


def eliminar_archivo_transacciones(
    cursor, rut, oae_header, perfil, oae_id, s3=None, validar_periodo: bool = True
) -> tuple[dict, int]:
    """
    Devuelve (respuesta, status_code) igual que DELETE /transacciones/archivo?oae_id=
    con headers rut/oae/perfil. Los ids deben venir como int (como los deja SecurityHeaders).
    """
    if not perfil_valido(cursor, rut, oae_header, perfil):
        return {"message": ERROR_PERFIL}, 403
    if not puede_borrar(cursor, perfil):
        logger.info(ERROR_PERMISOS)
        return {"message": ERROR_PERMISOS}, 403

    oae = oae_permitida(oae_header, oae_id, perfil, cursor=cursor)
    if oae is None:
        return {"Error": "Acceso de usuario no permitido"}, 401

    if validar_periodo and perfil != PERFIL_ADMIN:
        try:
            body, _ = estado_periodo_actual(oae, "transacciones")
        except Exception:
            logger.exception(PERIODOS_NO_DISPONIBLE)
            return {"message": PERIODOS_NO_DISPONIBLE_EXCEP}, 503

        if body.get("periodo_abierto") is not True:
            return {"message": FUERA_PERIODO}, 423

    nombre = nombre_archivo(cursor, oae)
    if not nombre:
        return {"message": ['"No hay archivo asociado a la oae"']}, 404

    borrar_archivo(cursor, oae, rut, nombre, s3=s3)
    return {"message": ['"Se ha eliminado el registro"']}, 200


def eliminar(rut, oae_header, perfil, oae_id, validar_periodo: bool = True) -> tuple[dict, int]:
    """Igual que eliminar_archivo_transacciones, abriendo su propia conexión."""
    from backend.shared.db_connector.connector import DbConnector

    with DbConnector() as cursor:
        return eliminar_archivo_transacciones(cursor, rut, oae_header, perfil, oae_id, validar_periodo=validar_periodo)
