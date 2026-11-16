import logging
import os
import pytz
from urllib.parse import urljoin

from datetime import datetime
from pypika import Table, Order, functions as fn
from pypika.functions import Cast
from pypika import PostgreSQLQuery as Query
from rq import get_current_job

from backend.modules.caracterizacion.utils.db import DbConnector, Cache
from .formulario import NotAdminError
import requests

logger = logging.getLogger(__name__)
cache = Cache(os.getenv("REDIS_HOST"), os.getenv("REDIS_PORT"), ttl=180, bd=10)
TIME_FORMAT = os.getenv("TIME_FORMAT", "%Y-%m-%d %H:%M:%S")
TIME_ZONE = os.getenv("TIME_ZONE", "Chile/Continental")

santiagoTz = pytz.timezone(TIME_ZONE)
CTD_TIMEOUT = float(os.getenv("CTD_TIMEOUT") or 5)

###   TABLAS   ###
instituciones = Table("instituciones", schema="cpat")
pa = Table("procedimiento_administrativo", schema="cpat")
respuestas = Table("respuestas", schema="cpat")
tbl_instituciones = Table("instituciones", schema="cpat")


def get_institucion_tipo(oae_id: int = None):
    """
    Devuelve el tipo de la institucion.

    Returns:
    Subsecretaría, Servicio, Ministerio, etc
    """
    query = Query.from_(instituciones).select("tipo").where(instituciones.id == oae_id)

    try:
        with DbConnector(return_cursor=True) as cursor:
            cursor.execute(query.get_sql())
            result = cursor.fetchone()
            if result is not None:
                return result["tipo"]
            return None

    except Exception as e:
        logger.exception(f"Error al consultar el tipo de institucion: {str(e)}")


def get_instituciones_code_and_name(limit=None, oae_id: int = None):
    """
    Retorna: Codigo alfanumerico de la institucion mas la descripcion desde la BD.

    Filtro:
    - Instituciones de tipo Ministerio si el tipo de instuticion no es Ministerio.
    """
    logger.info("Ingresando a la funcion 'get_instituciones_code_and_name'")

    try:
        cache_key = f"instituciones_{limit}"
        logger.debug(f"Buscando en cache: {cache_key}")
        cached_data = cache.get_dict(cache_key)

        if cached_data:
            logger.info("Cache hit")
            return cached_data

        institucion_tipo = get_institucion_tipo(oae_id)

        filter_instituciones = (instituciones.tipo != "Ministerio") if institucion_tipo != "Ministerio" else None

        query = (
            Query.from_(instituciones).select("codigo", "descripcion").where(filter_instituciones)
            if filter_instituciones
            else None
        )
        query = query.orderby("descripcion", order=Order.asc)

        if limit:
            query = query.limit(limit)

        with DbConnector(return_cursor=True) as cursor:
            cursor.execute(query.get_sql())
            result = cursor.fetchall()

            retval = {row["codigo"]: row["descripcion"] for row in result}

            logger.info("Retornando el resultado de la consulta")
            cache.set_dict(cache_key, retval)
            return retval

    except Exception as e:
        logger.exception(f"Error en el proceso de insercion de tramites: {e}")
        return []


PERFIL_ADMIN_ID = int(os.getenv("PERFIL_ADMIN_ID") or 1)
INVITADO_GENERAL_ID = int(os.getenv("INVITADO_GENERAL_ID") or 6)
INVITADO_MINISTERIAL_ID = int(os.getenv("INVITADO_MINISTERIAL_ID") or 7)


def get_pas_filter(perfil_id: int, rut: int, oae_id: int) -> dict:
    """
    Retorna un diccionario con el id numerico de las OAE y su nombre.
    Verifica que el RUT perfil Admin.

    Retorna:
    - 1. Admin/Invitado General: No devolver instituciones de tipo Ministerio.
    - 2. Invitado Ministerial: todas las oae que tengan como padre esa misma oae
    """
    logger.info("Ingresando a la funcion 'get_pas_filter'")

    cache_key = f"pas_filter_{rut}_{oae_id}"
    logger.debug(f"Buscando en cache: {cache_key}")
    cached_data = cache.get_dict(cache_key)

    if cached_data:
        logger.debug("Cache Hit. Obteniendo datos de la caché")
        return cached_data

    is_rut_admin_ig = perfil_id in [PERFIL_ADMIN_ID, INVITADO_GENERAL_ID]
    is_rut_im: bool = perfil_id in [INVITADO_MINISTERIAL_ID]

    if is_rut_admin_ig:
        logger.debug("El RUT es un admin o un invitado general")
        filter_instituciones = instituciones.tipo != "Ministerio"

    elif is_rut_im:
        logger.debug("El RUT es un invitado Ministerial")
        filter_instituciones = instituciones.padre == oae_id
    else:
        logger.info("El RUT no es admin, invitado general o invitado Ministerial")
        raise NotAdminError()

    # order query by descripcion asc
    query = (
        Query.from_(instituciones)
        .select("id", "descripcion")
        .where(filter_instituciones)
        .where(instituciones.vigente == True)
        .orderby("descripcion", order=Order.asc)
    )
    logger.debug({f"Query para pas_filter: \n{query.get_sql()}"})

    with DbConnector() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(query.get_sql())
                result = cursor.fetchall()

                logger.debug(f"Resultado de pas_filter: \n{result}")

                retval = {row["id"]: row["descripcion"] for row in result}

                logger.info("Retornando el resultado de la consulta")
                cache.set_dict(cache_key, retval)
                return retval

        except Exception as e:
            logger.exception(f"Error en el proceso de get_pas_filter {e}")
            return {}


def carga_ctd_data(rut: str = None):
    """Lee data de instituciones, consume data servicio ctd la compara e inserta"""
    inicio = datetime.now(santiagoTz)
    logger.info(f"carga_ctd_data: inicio {inicio.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    instituciones_procesadas = 0
    instituciones_con_error = 0
    try:
        query_instituciones = (
            Query.from_(tbl_instituciones)
            .select("codigo", "id")
            .where(tbl_instituciones.tipo.notin(["MIN", "Ministerio", "DPP", "DPR"]))
            .where(
                tbl_instituciones.codigo.notin(
                    [
                        "PE-SER-00127",
                        "PE-SER-00136",
                        "PE-SER-00113",
                        "PE-SER-00114",
                        "PE-SER-00115",
                        "PE-SER-00117",
                        "PE-SER-00118",
                        "PE-SER-00119",
                        "PE-SER-00120",
                        "PE-SER-00121",
                        "PE-SER-00122",
                        "PE-SER-00123",
                        "PE-SER-00124",
                        "PE-SER-00125",
                        "PE-SER-00126",
                        "PE-SER-00116",
                    ]
                )
            )
        )

        get_sql = query_instituciones.get_sql()
        # logger.info(f'SQL de Instituciones: {get_sql}')
        cantidad_instituciones = 0
        job = get_current_job()
        with DbConnector() as conn:
            with conn.cursor() as cursor:
                cursor.execute(get_sql)
                data_instituciones = cursor.fetchall()
                cantidad_instituciones = len(data_instituciones)

                for item_institucion in data_instituciones:
                    institucion_id = item_institucion["id"]
                    institucion_codigo = item_institucion["codigo"]
                    try:
                        nombre_completo = ""
                        correo = ""
                        ctd_flag = False
                        iproc_correcta = []
                        iproc_error = []
                        procesados = []

                        if not institucion_codigo is None:
                            base_ctd = (os.getenv("URL_CTD") or "").rstrip("/") + "/"
                            url = urljoin(base_ctd, "ctd_info_codigo?eclectocodigo=")
                            request_ctd = requests.get(f"{url}{institucion_codigo}", timeout=CTD_TIMEOUT)
                            data_ctd = request_ctd.json() if request_ctd.status_code == 200 else []

                            for item in data_ctd:
                                if item["calidad"].lower() == "titular" and item["estado"].lower() == "vigente":
                                    nombre_completo = (
                                        item["nombre_completo"] if item["nombre_completo"] is not None else ""
                                    )
                                    correo = (
                                        item["correo_electronico"] if item["correo_electronico"] is not None else ""
                                    )
                                    rut_titular = item["rut"] if item["rut"] is not None else ""
                                    ctd_flag = True
                                    break

                            if ctd_flag is False:
                                for item in data_ctd:
                                    if item["calidad"].lower() == "subrogante" and item["estado"].lower() == "vigente":
                                        nombre_completo = (
                                            item["nombre_completo"] if item["nombre_completo"] is not None else ""
                                        )
                                        correo = (
                                            item["correo_electronico"] if item["correo_electronico"] is not None else ""
                                        )
                                        rut_titular = item["rut"] if item["rut"] is not None else ""
                                        ctd_flag = True
                                        break

                            if ctd_flag is True:
                                from backend.shared.entorno import es_produccion

                                correo = correo.strip() if es_produccion() else None
                                data = [str(rut_titular), str(nombre_completo), correo, str(institucion_id), str(rut)]
                                query_funcion = "select * from cpat.f_actualiza_ctd_institucion(%s);"
                                procesados.append(data)
                                cursor.execute(query_funcion, (data,))
                                resultado = cursor.fetchall()

                                if resultado[0]["f_actualiza_ctd_institucion"] != 200:
                                    logger.error(
                                        f"Error al actualizar la Institución: {institucion_codigo} - {institucion_id}"
                                    )
                                    iproc_error.append(
                                        {"codigo": institucion_codigo, "id": institucion_id, "error": "error en query"}
                                    )
                                else:
                                    iproc_correcta.append({"codigo": institucion_codigo, "id": institucion_id})
                            else:
                                logger.error(
                                    f"No se encontro CTD para la Institución: {institucion_codigo} - {institucion_id}"
                                )
                                iproc_error.append(
                                    {"codigo": institucion_codigo, "id": institucion_id, "error": "error en servicio"}
                                )
                        else:
                            logger.error(f"Institución sin codigo - {institucion_id}")
                            iproc_error.append(
                                {
                                    "codigo": institucion_codigo,
                                    "id": institucion_id,
                                    "error": "error en institucion sin codigo",
                                }
                            )
                    except Exception as e:
                        # Un error de una institución (red, SSL, respuesta inválida, BD) no detiene el resto
                        logger.error(f"Error procesando la Institución: {institucion_codigo} - {institucion_id}: {e}")
                        instituciones_con_error += 1

                    instituciones_procesadas += 1
                    avance_tarea = 100 * instituciones_procesadas / cantidad_instituciones

                    if job is not None:
                        job.meta["avance"] = avance_tarea
                        job.save_meta()
        logger.info(
            f"Instituciones {cantidad_instituciones} - procesadas: {instituciones_procesadas} - "
            f"con error de proceso: {instituciones_con_error}"
        )
    except Exception as e:
        logger.error(f"Error en carga_ctd_data: {e}")

    fin = datetime.now(santiagoTz)
    logger.info(f"carga_ctd_data: fin {fin.strftime('%Y-%m-%d %H:%M:%S %Z')} - duración: {fin - inicio}")
    return instituciones_procesadas
