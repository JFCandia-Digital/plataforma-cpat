import json
import logging
import os
import pytz
from urllib.parse import urljoin

from datetime import datetime
from marshmallow.exceptions import ValidationError
from pypika import Table, Order, functions as fn
from pypika.functions import Cast
from pypika import PostgreSQLQuery as Query
from typing import Union
from rq import get_current_job

from backend.modules.caracterizacion.actions.integrations import rnt_login, pull_tramites_from_rnt
from backend.modules.caracterizacion.models.forms import TramiteRnt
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


class RNTUpdateException(Exception):
    pass


### FUNCIONES ###


def load_rnt_data(limit: int = None):
    """
    Toma datos del servicio externo 'tramitesrnt' y lo inserta a las tablas
    'procedimientos_administrativos' y 'respuestas'

    :param limit: para uso en pruebas o por alguna otra necesidad.
    """
    logger.info("Ingresando a la funcion load_rnt_data")

    URL_RNT = os.getenv("RNT_URL")
    RNT_LOGIN_URL = os.getenv("RNT_LOGIN_URL")
    RNT_LOGIN = os.getenv("RNT_LOGIN")
    RNT_PASSWORD = os.getenv("RNT_PASSWORD")

    TOKEN = rnt_login(RNT_LOGIN_URL, RNT_LOGIN, RNT_PASSWORD)
    logger.debug(f"El token es {isinstance(TOKEN, dict)}")

    counting_tramites = 0
    counting_oaes_rnt = 0
    avance_job = 0
    job = get_current_job()
    logger.info(f"job: {job}")

    oaes_codes = [row["codigo"] for row in cpat_oaes_codes(limit=limit)]
    total_oaes = len(oaes_codes)

    datos_por_organizacion = []
    oaes_sin_tramites = []

    datos_por_organizacion = pull_tramites_from_rnt(URL_RNT, oaes_codes, TOKEN["access_token"])

    logger.info(f"Cantidad de organizaciones de RNT: {len(datos_por_organizacion)}")

    for registros_oae in datos_por_organizacion:
        """
        Ejmplo de registros_oae:
        {
            "id":NN,
            "institucion":"Nombre Institucion",
            "codigo":"XX-YYY-NNNN",
            "tramites":[
                {
                    "institucion_id":NN,
                    "codigo_tramite":"1234567890",
                    "nombre":"Nombre del Registro",
                    "descripcion":"Descripcion del registro",
                    "nivel_digitalizacion":6
                }
            ]
        }
        """
        tramites_to_process = []
        counting_oaes_rnt += 1

        tramites_to_process = registros_oae["tramites"]
        institution_code = registros_oae["codigo"]
        institution_name = registros_oae["institucion"]
        logger.debug(f"Procesando tramites de la institucion {institution_code}")

        if len(tramites_to_process) == 0:
            logger.warning(f"No hay tramites para la institucion {registros_oae['codigo']}")
            oaes_sin_tramites.append(registros_oae)
            continue

        registros_oae_procesados = process_tramites(tramites_to_process, institution_code)

        # Para el upsert
        id_institucion = find_id_by_code(code=institution_code, name=institution_name)

        for tramite in registros_oae_procesados:
            logger.debug(f"Procesando tramite {tramite}")
            __upsert_tramites(tramite, id_institucion)
            counting_tramites += 1
            avance_job = 100 * counting_oaes_rnt / total_oaes

        if job is not None:
            job.meta["avance"] = avance_job
            job.save_meta()

    logger.info(f"Se procesaron {counting_tramites} tramites oct")
    logger.info(f"total_oaes de RNT: {counting_oaes_rnt}")
    logger.info(f"oaes_sin_tramites: {oaes_sin_tramites}")
    logger.info(f"total_oaes en CPAT: {total_oaes}")

    return counting_tramites


def process_tramites(tramites: dict, institution_code: Union[str, None]) -> list:
    """
    Parámetros:
    - tramites (dict): Un diccionario que contiene información sobre trámites.
    - institution_code (Union[str, None]): Código de la institución a la que pertenecen los trámites.

    Retorna:
    - Una lista de objetos que representan los trámites procesados.

    Si no se puede obtener el código de la institución (institution_code es None),
    se lanza una excepción RNTUpdateException.

    Procesa los tramites (records) de uno en uno para solo guardar lo siguiente:
    - codigo_rnt: codigo único proviniento de RNT
    - nombre_proceso_administrativo: Nombre del registro
    - codigo: Código alfanumérico que identifica a cuál OAE pertenece el registro
    - descripcion: Campo opcional

    Ejemplo de uso:
    tramites = [{'codigo_tramite': '123', 'nombre': 'Trámite A', 'codigo_institucion': 'OAE1', 'descripcion': 'Descripción A'},
               {'codigo_tramite': '456', 'nombre': 'Trámite B', 'codigo_institucion': 'OAE2'}]
    institution_code = 'OAE1'
    trámites_procesados = process_tramites(tramites, institution_code)

    """
    if institution_code is None:
        raise RNTUpdateException("No se pudo obtener el codigo de la institucion desde RNT")

    records = []
    for tramite_rnt in tramites:
        logger.debug(f"Procesando tramite: {tramite_rnt.get('codigo_tramite', '')}")
        try:
            record = {
                "codigo_rnt": tramite_rnt.get("codigo_tramite", None),
                "nombre_proceso_administrativo": tramite_rnt.get("nombre", None),
                "codigo_institucion": institution_code,
                "descripcion": tramite_rnt.get("descripcion", None),
            }

            schema_errors = TramiteRnt().validate(record)
            if schema_errors:
                logger.error(schema_errors)
                raise ValidationError(schema_errors)

            logger.debug(f"Procesando record\n{record}")
        except ValidationError as e:
            logger.warning(f"Tramite {tramite_rnt['codigo_tramite']} con campos invalidos: {str(e)}")
            logger.info(tramite_rnt)
        else:
            records.append(record)

    return records


def find_id_by_code(code: str, name: str) -> Union[int, None]:
    """
    Busca el id de la institución por su código.
    Si no se encuentra, se lanza un log warning.
    """
    query = Query.from_(instituciones).select(instituciones.id).where(instituciones.codigo == code)
    with DbConnector(return_cursor=True) as cursor:
        cursor.execute(query.get_sql())
        result = cursor.fetchone()
        if result is None:
            logger.warning(f"Missing {code} in local: {name}")
            return None
        return result["id"]


def insert_into_respuestas(query, pa_id, id_pregunta, metadata, rut_creador, fecha, id_alternativa):
    """
    Inserts a new row into the 'respuestas' table.

    Args:
        query (pypika.Query): The base query for inserting into the 'respuestas' table.
        pa_id (int): The ID of the procedure.
        id_pregunta (int): The ID of the question.
        metadata (dict): The metadata for the procedure.
        rut_creador (str): The RUT of the creator.
        fecha (datetime): The creation and update date.
        id_alternativa (int): The ID of the alternative.

    Returns:
        pypika.Query: The query after the insert operation.
    """
    return query.insert(pa_id, 1, id_pregunta, 1, json.dumps(metadata), rut_creador, fecha, fecha, id_alternativa)


FIELDS_FOR_PA = [
    "nombre_proceso_administrativo",
    "codigo_rnt",
    "id_institucion",
    "descripcion",
    "activo",
    "tipo_procedimiento",
    "estado",
    "fecha_creacion",
    "fecha_actualizacion",
]

metadata_template_nombre = {"id_alternativas_escogidas": [], "texto_libre": ""}
metadata_template_descripcion = {"id_alternativas_escogidas": [], "texto_libre": ""}


def __upsert_tramites(registro, id_institucion: int) -> None:
    """
    Cada registro (record) de cada OAE es un tramite.
    Se insertan a la BD por separado, a procedimientos_administrativos y respuestas

    Si el registro ya existe, se actualiza en base a codigo_rnt.
    """

    #### Tabla procedimiento_administrativo ####

    query = (
        Query.into(pa)
        .columns(*FIELDS_FOR_PA)
        .insert(
            registro.get("nombre_proceso_administrativo", None),
            registro.get("codigo_rnt", None),
            id_institucion,
            registro.get("descripcion", None),
            True,
            "TR",
            "Pendiente",
            datetime.utcnow().strftime(TIME_FORMAT),
            datetime.utcnow().strftime(TIME_FORMAT),
        )
    )

    # Si el registro ya existe, se actualiza.
    query = query.on_conflict("codigo_rnt")  # From RNT. It should be unique.
    query = query.do_update("descripcion", registro.get("descripcion"))
    query = query.do_update("nombre_proceso_administrativo", registro.get("nombre_proceso_administrativo"))
    query = query.returning("id")

    # Agregar los campos obligatorios a respuestas
    fecha = datetime.now(santiagoTz).strftime(TIME_FORMAT)
    nombre_pa_metadata = metadata_template_nombre
    nombre_pa_metadata["texto_libre"] = registro.get("nombre_proceso_administrativo")

    descripcion_metadata = metadata_template_descripcion
    descripcion_metadata["texto_libre"] = registro.get("descripcion")

    codigo_tramite = registro.get("codigo_tramite")

    try:
        with DbConnector(return_cursor=True) as cursor:
            try:
                ## Inserta a la tabla procedimiento_administrativo
                cursor.execute(query.get_sql())
                result = cursor.fetchone()
                rut_creador = os.getenv("RUT_CREADOR_RNT")

                # Si se inserta correctamente, se debe insertar las respuestas.
                if result is None:
                    raise RNTUpdateException("El registo no ha retornado un ID.")

                pa_id = result["id"]  # ID del registro insertado

                ## Tabla respuestas

                query_respuestas_nombre = query_respuestas_descripcion = Query.into(respuestas).columns(
                    "id_procedimiento",
                    "indice",
                    "id_pregunta",
                    "index_alternativa",
                    "metadata",
                    "rut_creador",
                    "fecha_creacion",
                    "fecha_actualizacion",
                    "id_alternativa",
                )

                base_query = Query.into(respuestas).columns(
                    "id_procedimiento",
                    "indice",
                    "id_pregunta",
                    "index_alternativa",
                    "metadata",
                    "rut_creador",
                    "fecha_creacion",
                    "fecha_actualizacion",
                    "id_alternativa",
                )

                # Insert for 'nombre'
                query_respuestas_nombre = insert_into_respuestas(
                    base_query, pa_id, 2, nombre_pa_metadata, rut_creador, fecha, 262
                )

                cursor.execute(query_respuestas_nombre.get_sql())

                # Insert for 'descripcion'
                query_respuestas_descripcion = insert_into_respuestas(
                    base_query, pa_id, 3, descripcion_metadata, rut_creador, fecha, 263
                )

                cursor.execute(query_respuestas_descripcion.get_sql())

                cursor.connection.commit()
            except Exception as e:
                logger.warning(f"Registro {codigo_tramite} no ha podido ser actualizado: {e}")
                cursor.connection.rollback()

    except Exception as e:
        logger.exception(f"Error en el proceso de insercion de tramites: {e}")


def __get_instituciones(limit=None, filter=None):
    """
    Realiza la consulta a la DB
    """
    try:
        with DbConnector(return_cursor=True) as cursor:
            query = Query.from_(instituciones).select("codigo", "id")
            if filter:
                query.where(filter)
            if limit:
                query = query.limit(limit)
            logger.debug(query.get_sql())
            cursor.execute(query.get_sql())
            result = cursor.fetchall()
            return result

    except Exception:
        logger.exception("Error al consultar instituciones")


def cpat_oaes_codes(limit=None, filter=None):
    """
    Devuelve un diccionario con los codigos de las OAE de la base de datos
    """
    items = __get_instituciones(limit, filter)
    for row in items:
        yield {"codigo": row["codigo"], "id": row["id"]}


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
