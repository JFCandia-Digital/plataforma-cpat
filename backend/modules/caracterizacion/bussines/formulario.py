import json
import logging
import os, pytz
from flask import g
from datetime import datetime
from json.decoder import JSONDecodeError
from psycopg2 import IntegrityError, DataError
from psycopg2.errors import UniqueViolation
from pypika import Table, Order, JoinType
from pypika import PostgreSQLQuery as Query
from pypika import functions as fn, Case
from pypika import CustomFunction, Parameter
from typing import Dict, List, Union

from backend.modules.caracterizacion.utils.db import DbConnector, execute_query
from backend.modules.caracterizacion.actions.periodos_service import fetch_preguntas_habilitadas
from backend.shared.archivo_transacciones import eliminar as eliminar_archivo_transacciones
from backend.modules.caracterizacion.utils.db import cache, Cache
from backend.modules.caracterizacion.utils.exceptions import IntegrityException, IncompatibleData
from backend.modules.caracterizacion.utils.helpers import DateTimeEncoder, is_allowed_by_access

from backend.modules.caracterizacion.utils.code_generator import IntegracionCodificador
from backend.modules.administracion.scripts.code_generator import create_body_data_endpoint
from backend.modules.caracterizacion.utils.respuesta_rows import (
    COLS_SELECT_RESPUESTAS,
    map_respuesta_row,
    pregunta_id_from_row,
    tipo_procedimiento_from_row,
)
import pandas as pd
from tabulate import tabulate
import re
import psycopg2.extras
from sqlalchemy import text

logger = logging.getLogger(__name__)
# logger.info("Inicializando modulo: Caracterización")
redis_cache = Cache(os.getenv("REDIS_HOST"), os.getenv("REDIS_PORT"))
# redis_cache = Cache(os.getenv('REDIS_URL'))
TIME_ZONE = os.getenv("TIME_ZONE", "Chile/Continental")
TIME_FORMAT = os.getenv("TIME_FORMAT", "%Y-%m-%dT%H:%M:%S+03:00")

santiagoTz = pytz.timezone(TIME_ZONE)

# Identificador de preguntas
ELIMIMINAR_ARCHIVO_TRX = os.getenv("ELIMIMINAR_ARCHIVO_TRX", "DROP_TRANSACCIONES")
ID_NIVEL_DIGITALIZACION = os.getenv("ID_NIVEL_DIGITALIZACION", 23)
ID_NIVEL_0 = os.getenv("ID_NIVEL_0", 83)

# Identificadores de perfiles (env llega como string; comparar con headers int)
PERFIL_ADMIN_ID = int(os.getenv("PERFIL_ADMIN_ID") or 1)
PERFIL_CTD_ID = int(os.getenv("PERFIL_CTD_ID") or 2)
PERFIL_EDITOR_ID = int(os.getenv("PERFIL_EDITOR_ID") or 4)
PERFIL_AI_ID = int(os.getenv("PERFIL_AI_ID") or 3)
PERFIL_INVITADO_GENERAL_ID = int(os.getenv("PERFIL_INVITADO_GENERAL_ID") or 6)
PERFIL_INVITADO_MINISTERIAL_ID = int(os.getenv("PERFIL_INVITADO_MINISTERIAL_ID") or 7)

# Definimos las tablas
schema = "cpat"
preguntas = Table("preguntas", schema=schema)
respuestas = Table("respuestas", schema=schema)
alternativas = Table("alternativas", schema=schema)
procedimientos = Table("procedimiento_administrativo", schema=schema)
usuarios_instituciones_perfiles = Table("usuarios_instituciones_perfiles", schema=schema)
instituciones = Table("instituciones", schema=schema)
accesos = Table("accesos", schema=schema)
periodos_instituciones = Table("periodos_instituciones", schema=schema)
periodos = Table("periodos", schema=schema)
auditoria = Table("auditoria_integracion_cod", schema=schema)


def get_id_pregunta_canales() -> int:
    """
    Obtiene el id de la pregunta que contiene los canales digitales.
    """
    try:
        query = Query.from_(preguntas).select("id_pregunta", "acciones")
        result = execute_query(query, many=True)
        for row in result:
            action = json.loads(row["acciones"])
            if "trigger" not in action:
                continue
            elif action["trigger"] == ELIMIMINAR_ARCHIVO_TRX:
                return row["id_pregunta"]

        return 27
    except Exception:
        logger.warning("ID actualizacion de transacciones por defecto.")
        return 27


def obtener_id_pregunta_canales() -> int:
    """
    Id de la pregunta de canales digitales (cacheado en Redis). Se calcula al usarse, no al importar el módulo.
    """
    return int(redis_cache.get_or_set("ID_PREGUNTA_CANALES", get_id_pregunta_canales))


class NotFoundDataException(Exception):
    pass


class ProcessClosedException(Exception):
    pass


class NotAdminError(Exception):
    pass


def __check_periodos(oae: int) -> None:
    """
    Verifica que un periodo esté abierto.
    """
    if type(oae) != int:
        raise ProcessClosedException(f"El identificador de oae no es un numero valido {oae}")

    result = fetch_preguntas_habilitadas(oae)

    # logger.info(f'Result de __check_periodos: {result}')
    if result is None:
        raise ProcessClosedException("El servicio no ha retornado datos.")

    if not result["periodo_abierto"]:
        raise ProcessClosedException("El periodo de actualización ha cerrado, no puede seguir editando.")
    # logger.info('Periodo abierto')


def _purge_transactions(oae_id: int, rut: int, perfil_id: int) -> None:
    # logger.info(
    # f'La OAE: {oae_id} ha cambiado su canal digital, se cancelarán las transacciones subidas para este periodo'
    # )
    try:
        response, status_code = eliminar_archivo_transacciones(
            rut=int(rut), oae_header=int(oae_id), perfil=int(perfil_id), oae_id=int(oae_id), validar_periodo=False
        )

        if status_code == 200:
            # logger.info('Archivo de transacciones eliminado correctamente.')
            pass

        elif status_code == 404:
            # El 404 no es realmente un problema.
            pass
        else:
            pass
    except Exception:
        logger.exception("Ha ocurrido un error al intentar eliminar un archivo de trx")


def check_pa_is_deleted(id_procedimiento: int) -> bool:
    """
    Verfica que un PA se encuentre en estado 'Eliminado'.
    """
    # logger.info('Accediendo a: check_pa_is_deleted()')
    query = Query.from_(procedimientos).select("estado").where(procedimientos.id == id_procedimiento)

    try:
        with DbConnector(return_cursor=True) as cursor:
            cursor.execute(query.get_sql())
            result = cursor.fetchone()
            if result is not None:
                return result["estado"] == "Eliminado"

    except Exception as e:
        logger.exception(f"Error al consultar el perfil del usuario {str(e)}")


def is_rut_a_profile_id(rut_number: int, oae_id: int, profiles: Union[list, int] = PERFIL_ADMIN_ID) -> bool:
    """
    Compara si el rut tiene el mismo perfil_id que el perfil_compare.
    Sirve para verificar que un rut tenga el perfil_id con sus permisos.

    :param perfil_compare: Por defecto es Admin. Puede ser lista de ids o uno solo.
    """
    # logger.info('Accediendo a: is_rut_a_profile_id()')

    if not isinstance(profiles, list):
        profiles = [profiles]

    query = (
        Query.from_(usuarios_instituciones_perfiles)
        .select("perfil_id")
        .where((usuarios_instituciones_perfiles.rut == rut_number) & (usuarios_instituciones_perfiles.oae_id == oae_id))
        .orderby("perfil_id", order=Order.asc)
        .limit(1)
    )

    # logger.info(f'Query para is_admin: {query.get_sql()}')

    try:
        with DbConnector(return_cursor=True) as cursor:
            cursor.execute(query.get_sql())
            result = cursor.fetchone()
            if result is not None:
                # logger.info(f"Resultado is admin: {result['perfil_id'] in profiles}")
                return result["perfil_id"] in profiles
            return False

    except Exception as e:
        logger.exception(f"Error al consultar el perfil del usuario {str(e)}")
        return False


############################

# CRUD para procedimientos
# administrativos

############################


COLS_CREATE_PA = [
    "tipo_procedimiento",
    "id_institucion",
    "activo",
    "estado",
    "fecha_creacion",
    "fecha_actualizacion",
    "nombre_proceso_administrativo",
    "codigo_procedimiento",
]


def create_procedimiento(procedimiento, perfil_id):
    """
    Crea un procedimiento administrativo.
    Retorna el id del procedimiento creado.
    Si el rut es un rut de administrador, no se verifica el periodo abierto.
    """
    # logger.info('Creando nuevo procedimiento')
    id_institucion = procedimiento["id_institucion"]
    # logger.info(f'Para id institucion: {id_institucion}')

    # Check si el rut es un rut de administrador
    rut_is_admin = perfil_id in [PERFIL_ADMIN_ID]

    if not rut_is_admin:  # bypass si el rut es admin
        __check_periodos(id_institucion)

    codigo_procedimiento = generate_cod_pa_by_id_institutions(id_institucion, procedimiento["tipo_procedimiento"])

    query = (
        Query.into(procedimientos)
        .columns(*COLS_CREATE_PA)
        .insert(
            procedimiento["tipo_procedimiento"],
            id_institucion,
            True,
            "Pendiente",
            procedimiento["fecha_creacion"],
            procedimiento["fecha_actualizacion"],
            procedimiento["nombre_proceso_administrativo"],
            codigo_procedimiento,
        )
        .returning("id")
    )

    # logger.info(query.get_sql())
    try:
        with DbConnector(return_cursor=True) as cursor:
            cursor.execute(query.get_sql())
            result = cursor.fetchone()
            g.data = getattr(g, "data", {})
            g.data["codigo_procedimiento"] = codigo_procedimiento
            return result["id"]
    except (IntegrityError, UniqueViolation) as e:
        logger.exception(
            "Error de integridad, posiblemente debido a una restricción de clave foránea. Detalles: %s", str(e)
        )
        raise IntegrityException(e)
    except DataError as e:
        logger.exception("Error de datos, posiblemente debido a tipos de datos incompatibles. Detalles: %s", str(e))
        raise IncompatibleData(e)


def create_read_procedimiento_query(select_cols: list, oae_id: int, id_procedimiento: int):
    """
    Crea la query para read_procedimiento. Busca en la tabla 'procedimientos'.
    """
    # logger.info(f'create_read_procedimiento_query para id_procedimiento: {id_procedimiento}')

    ACTIVE_PA_CONDITION = procedimientos.activo == True

    query = Query.from_(procedimientos).left_join(respuestas)
    query = query.on(
        (procedimientos.id == respuestas.id_procedimiento) & respuestas.id_pregunta == ID_NIVEL_DIGITALIZACION
    )
    query = query.select(*select_cols).where(ACTIVE_PA_CONDITION)

    if id_procedimiento:
        query = query.where(procedimientos.id == id_procedimiento)

    if oae_id:
        query = query.where(procedimientos.id_institucion == oae_id)

    return query


READ_PROCEDIMIENTOS_COLS = [
    procedimientos.id,
    procedimientos.codigo_procedimiento,
    procedimientos.nombre_proceso_administrativo,
    procedimientos.tipo_procedimiento,
    procedimientos.id_institucion,
    procedimientos.activo,
    procedimientos.estado,
    procedimientos.descripcion,
    procedimientos.fecha_creacion,
    procedimientos.fecha_actualizacion,
    procedimientos.digital,
    respuestas.metadata,
]

KEYS_READ_PROCEDIMIENTOS = [
    "id",
    "codigo_procedimiento",
    "nombre_proceso_administrativo",
    "tipo_procedimiento",
    "id_institucion",
    "activo",
    "estado",
    "descripcion",
    "fecha_creacion",
    "fecha_actualizacion",
    "digital",
]


def read_procedimiento(perfil_id: int, oae_id: int = None, id_procedimiento: int = None):
    """
    Retorna uno o mas PAs (o registros) a partir de una oae o del codigo del procedimiento.
    Devuelve sólo los PAs con el campo activo en True por regla de negocio.

    Si no se especifican oae_id y id_procedimiento y el perfil es Admin,
    se retornan todos los PAs.
    """
    # logger.info(f'Consultando oae: {oae_id}, pa: {id_procedimiento} en read_procedimiento().')
    if not oae_id and not id_procedimiento and perfil_id != PERFIL_ADMIN_ID:
        raise NotAdminError()

    if oae_id is None and id_procedimiento is None:
        # logger.info('No se encuentran parametros. Verificando si el perfil es Admin.')
        is_perfil_id_admin = perfil_id in [PERFIL_ADMIN_ID]
        if not is_perfil_id_admin:
            raise NotAdminError()

    query = create_read_procedimiento_query(READ_PROCEDIMIENTOS_COLS, oae_id, id_procedimiento)

    # logger.info(f"Query para Leer Procedimiento/s:\n{query.get_sql()}")
    try:
        # with DbConnector(return_cursor=True) as cursor:
        with DbConnector() as cursor:
            cursor.execute(query.get_sql())
            result = cursor.fetchall()
            result_dict = []
            for row in result:
                m = row["metadata"]
                # logger.info(f'METADATA: {m}')
                record = dict([(name, row[name]) for name in KEYS_READ_PROCEDIMIENTOS])
                metadata = row["metadata"]
                nivel_digitalizacion = None if metadata is None else get_value_from_metadata("texto_libre", metadata)
                record.update({"nivel_digitalizacion": nivel_digitalizacion})
                result_dict.append(record)
            # logger.info(result_dict)
            return result_dict
    except Exception as e:
        logger.exception(f"Error al Leer Procedimiento/s: {e}")
        return []


def pa_type_is_editable(status_pa: str, cod_pa: Union[str, None], oae: int, perfil_id: int) -> bool:
    """
    Reglas para que se pueda editar el Tipo de registro de un PA si:
        - El estado no esté en "Eliminado"
        - El PA tiene no código_procedimiento
        - Periodo abierto (bypass si es Admin)
        - El periodo está cerrado y es admin -> lo debe restaurar
    """
    # logger.info("Ingresando a la funcion pa_type_is_editable()")
    # logger.info(f"cod_pa: {cod_pa}")

    check_periodos = fetch_preguntas_habilitadas(oae)

    profile_state_admin = check_periodos.get("estado", "No encontrado")
    edit_type_allowed = _check_edit_form_allowed_by_permission(
        profile_id=perfil_id, status_pa=status_pa, profile_state_admin=profile_state_admin
    )
    edit_form_allowed_bool = edit_type_allowed.get("edit", False)
    # logger.info(f"edit_type_allowed: {edit_type_allowed}")

    pa_has_code = cod_pa not in [None, ""]
    # logger.info(f'PA has code: {pa_has_code}.')

    is_editable = True if (pa_has_code == False and edit_form_allowed_bool) else False
    # logger.info(f'is_editable: {is_editable}.')

    return is_editable


# read the access table and return the edit field (boolean) according the profile at the form


def get_value_from_metadata(key, data):
    if data is not None:
        metadata = json.loads(data)
        if key in metadata:
            return metadata[key]
    return None


@cache(cache=redis_cache, key="id_procedimiento", invalidate=True)
def update_procedimiento_tipo_registro(id_procedimiento, tipo_registro):
    """
    Actualiza el tipo de registro (PA).
    """

    with DbConnector() as conn:
        procedimientos = Table("procedimiento_administrativo", schema=schema)

        fecha_actualizacion = datetime.now(santiagoTz).strftime(TIME_FORMAT)
        query_procedimiento = (
            Query.update(procedimientos)
            .set(procedimientos.tipo_procedimiento, tipo_registro)
            .set(procedimientos.fecha_actualizacion, fecha_actualizacion)
            .where(
                procedimientos.id == id_procedimiento,
            )
        )
        try:
            with conn.cursor() as cursor:
                cursor.execute(query_procedimiento.get_sql())
                conn.commit()
                return True

        except Exception as e:
            logger.error(f"Error al actualizar tipo de procedimiento: {e}")


@cache(cache=redis_cache, key="id_procedimiento", invalidate=True)
def remove_procedimiento(
    id_procedimiento: int,
    fecha_actualizacion: datetime,
    rut: int,
    oae_id: int,
    perfil_id: int,
    oae_pa: int | None = None,
):
    """
    Pasa el campo 'estado' a Eliminado.
    Pasa el campo 'activo' a False de un PA si el usuario es Admin y el PA se encuentra Eliminado

    :param id_procedimiento: el identificador numérico del PA
    :param fecha_actualizacion: fecha en la cual se realizó la petición
    :param oae_id: institución de quien elimina (path); con ella se verifica si es Admin
    :param oae_pa: institución del PA. El Admin puede eliminar PAs de otra institución:
        la purga de transacciones debe ir a la del PA, no a la de su sesión.
    """

    query = (
        Query.update(procedimientos)
        .set(procedimientos.estado, "Eliminado")
        .set(procedimientos.fecha_actualizacion, fecha_actualizacion)
        .set(procedimientos.fecha_eliminacion, fecha_actualizacion)
        .set(procedimientos.estado_modificacion_registro, False)
        .where(procedimientos.id == id_procedimiento)
    )

    with DbConnector(return_cursor=True) as cursor:
        cursor.execute(query.get_sql())
        # result = cursor.fetchone()

    oae_purga = oae_pa if oae_pa is not None and int(perfil_id) == PERFIL_ADMIN_ID else oae_id
    _search_transactional_channels(oae_purga, rut, perfil_id, id_procedimiento)
    rut_is_admin = is_rut_a_profile_id(rut, oae_id)
    pa_is_deleted = check_pa_is_deleted(id_procedimiento)
    if rut_is_admin and pa_is_deleted:
        # Por regla, si un PA esta en 'Eliminado' y un Admin lo vuelve a eliminar,
        # entonces el PA se desactiva.
        query = (
            Query.update(procedimientos)
            .set(procedimientos.activo, False)
            .set(procedimientos.fecha_actualizacion, fecha_actualizacion)
            .where(procedimientos.id == id_procedimiento)
        )

    try:
        with DbConnector() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query.get_sql())
                conn.commit()
                return False, id_procedimiento
    except Exception:
        logger.exception(f"Error al Borrar Procedimiento {Exception}")
        return True, id_procedimiento


def _search_transactional_channels(oae_id: int, rut: int, perfil_id: int, id_procedimiento: int) -> None:
    try:
        # logger.info(f'Funcion _search_transactional_channels para eliminar TRX')
        with DbConnector(return_cursor=True) as cursor:
            query_canal = (
                Query.from_(procedimientos)
                .left_join(respuestas)
                .on(procedimientos.id == respuestas.id_procedimiento)
                .select(fn.Count("*"))
                .where(respuestas.id_pregunta == 27)
                .where(procedimientos.codigo_procedimiento.isnotnull())
                .where(procedimientos.id == id_procedimiento)
            )
            # logger.info(query_canal.get_sql())
            cursor.execute(query_canal.get_sql())
            result = cursor.fetchone()
            # logger.info(f"Retornando Cantidad de canales Transaccionales: {result}")

        if result is not None:
            if result["count"] > 0:
                # logger.info('Tiene canales transaccionales, hay que eliminar TRX')
                _purge_transactions(oae_id=oae_id, rut=rut, perfil_id=perfil_id)
            else:
                # logger.info('No tiene canales, no borra')
                pass
        else:
            # logger.info('No tiene canales, no borra')
            pass

    except Exception as e:
        logger.info(f"Error al buscar canales transaccionales en _search_transactional_channels: {e}")


def __preguntas_where_builder(aplicacion: str, query_pregunta):
    """
    Añade a la query un WHERE (actúa como left/right join), según el tipo de 'aplicacion':
    - PA: solo_pa y pa_tramite,
    - PT: pa_tramite, solo_pa, solo_tramite
    - TR: solo_tramite y pa_tramite
    """
    # Se basa en reglas definidas en:
    # https://docs.google.com/spreadsheets/d/1lmxGvWEiXb95n--_BJyyfe-2-jcfH5vQ/
    if aplicacion == "PA":
        query_pregunta = query_pregunta.where(
            (preguntas.aplicacion == "solo_pa")
            | (preguntas.aplicacion == "pa_tramite")
            | (preguntas.aplicacion.isnull())
            | (preguntas.aplicacion == "")
        )
    elif aplicacion == "PT":
        query_pregunta = query_pregunta.where(
            (preguntas.aplicacion == "pa_tramite")
            | (preguntas.aplicacion == "solo_pa")
            | (preguntas.aplicacion == "solo_tramite")
            | (preguntas.aplicacion.isnull())
            | (preguntas.aplicacion == "")
        )
    elif aplicacion == "TR":
        query_pregunta = query_pregunta.where(
            (preguntas.aplicacion == "solo_tramite")
            | (preguntas.aplicacion == "pa_tramite")
            | (preguntas.aplicacion.isnull())
            | (preguntas.aplicacion == "")
        )
    return query_pregunta


keys_alternativas = [
    "carga_hijo",
    "descripcion",
    "id_alternativa",
    "id_pregunta",
    "id_preguntas_hijas",
    "institucion",
    "labels",
    "acciones",
    "valor_defecto",
    "orden_alternativa",
]

COLS_SELECT_PROCEDIMIENTOS = [
    "id",
    "tipo_procedimiento",
    "estado",
    "id_institucion",
    "fecha_creacion",
    "fecha_actualizacion",
    "estado",
    "codigo_procedimiento",
]


def crear_pa_header(pa_id: int) -> dict:
    """
    Obtiene datos de un PA en base a su ID:
    - ID
    - Tipo
    - Estado
    - Institucion
    - Fecha Creacion
    - Fecha Actualizacion
    - Estado
    - codigo_procedimiento

    :param pa_id: ID del PA
    :return: Diccionario con los datos del PA
    :raises NotFoundDataException: Si el PA no existe
    :raises Exception: Si ocurre un error
    """
    # logger.info("Periodo esta abierto")

    query_proceso = Query.from_(procedimientos).select(*COLS_SELECT_PROCEDIMIENTOS).where(procedimientos.id == pa_id)

    # logger.info(query_proceso.get_sql())
    # Retorna registro o None si no encuentra
    result = execute_query(query_proceso, many=False)

    if result is None:
        raise NotFoundDataException(f"Procedimiento código {pa_id}, no existe")
    # logger.info(result)

    result = dict([(label, value) for label, value in result.items()])
    result["id_procedimiento"] = result.pop("id")

    return result


def __is_municipalidad(oae_id: int):
    # logger.info(f'Ingresando a la funcion is_municipalidad')

    query = Query.from_(instituciones).select("tipo").where(instituciones.id == oae_id)
    # logger.info(query.get_sql())
    result = execute_query(query)
    if result is not None:
        return result["tipo"] in ["Municipalidad", "MUN"]
        # return result['tipo'] == 'Municipalidad'
    else:
        raise NotFoundDataException(f"OAE no existe: {oae_id}")


COL_KEYS_PREGUNTAS = [
    "id_pregunta",
    "id_pregunta_padre",
    "tooltip_descripcion",
    "seccion",
    "tipo_validacion",
    "pregunta",
    "tipo_respuesta_render",
    "etiqueta_pregunta",
    "acciones",
    "grupo_id",
    "clonable",
]

filter_application_pregunta = {
    # Funciona como right/left join
    "PA": ["solo_pa", "", "pa_tramite"],
    "PT": ["pa_tramite", "", "solo_pa", "solo_tramite"],
    "TR": ["solo_tramite", "pa_tramite", ""],
}


def get_preguntas(oae_id: int, perfil_id: int, pa_id: int = None) -> dict:
    """
    Retorna todas las preguntas y alternativas del formulario junto a su encabezado.

    El encabezado incluye informacion como: estado, fecha de creacion
    y actualizacion, id institucion y procedimento, tipo procedimiento
    y si la edicion del tipo PA esta habilitada

    :param pa_id: Identificador de proceso Administrativo. Solo sirve para verificar las preguntas habilitadas.
    :param oae_id: Identificador de la OAE, se utiliza para determinar si es Municipalidad.
    :param perfil_id: Se utiliza para saber si es Admin.
    """
    # logger.info(f'Accediendo a get preguntas con OAE ID: {oae_id} y PA ID: {pa_id}')

    header_pa = None
    status_pa = None
    tipo_registro = None

    # Obtener las preguntas
    query_preguntas = Query.from_(preguntas).select(*COL_KEYS_PREGUNTAS)

    if pa_id is not None:  # Si es none, entonces se hace by pass al filtro
        header_pa = crear_pa_header(pa_id)  # Se busca el tipo de procedimiento
        # Se usa para determinar si el PA esta Eliminado
        status_pa = header_pa["estado"]
        tipo_registro = header_pa["tipo_procedimiento"]
        cod_procedimiento = header_pa["codigo_procedimiento"]
        # Se elimina el codigo de procedimiento para no mostrarlo en el encabezado
        # header_pa.pop('codigo_procedimiento')
        # campo para habilitar edicion de tipo de registro
        header_pa["edicion_tipo_pa_habilitada"] = pa_type_is_editable(
            status_pa=status_pa, cod_pa=cod_procedimiento, oae=oae_id, perfil_id=perfil_id
        )
        # logger.info(f'Header PA:\n{header_pa}')

        # Filtro segun el tipo del registro
        query_preguntas = query_preguntas.where(
            preguntas.aplicacion.isnull() | preguntas.aplicacion.isin(filter_application_pregunta[tipo_registro])
        )
        # Filtro para preguntas de RSH, filtro por institucion
        query_preguntas = query_preguntas.where(
            preguntas.institucion_id.isnull() | preguntas.institucion_id.like(f"%[{oae_id}]%")
        )

    query_preguntas = query_preguntas.where(preguntas.activo == True)
    query_preguntas = query_preguntas.orderby("secuencia", order=Order.asc)
    # logger.info(f'Query Preguntas:\n{query_preguntas.get_sql()}')

    set_preguntas = execute_query(query_preguntas, many=True)  # Traer las preguntas
    # logger.info(f'Se encontraron {len(set_preguntas)} preguntas')
    # logger.info(set_preguntas)

    # Traer las alternativas
    query_alternativas = Query.from_(alternativas).orderby("orden_alternativa", order=Order.asc)
    query_alternativas = query_alternativas.select(*keys_alternativas)

    # oae_id
    # logger.info("Antes de aplicar el filtro de municipalidad")
    # logger.info(f"result de __is_municipalidad", __is_municipalidad(oae_id))
    # Filtro Municipalidad
    if not __is_municipalidad(oae_id):
        # logger.info("Es Nivel Central")

        query_alternativas = query_alternativas.where(
            (
                (
                    (alternativas.institucion != "Municipalidad")
                    & (alternativas.id_pregunta == 4)
                    & (alternativas.institucion_id.isnull())
                )
                | ((alternativas.id_pregunta != 4) & (alternativas.institucion_id.isnull()))
            )
            | (alternativas.institucion_id.like(f"%[{oae_id}]%"))
        )
    else:
        # logger.info("Es Municipalidad")

        # Obtener las alternativas de la pregunta 4 que sean Municipalidad: https://arkho.atlassian.net/browse/CP-428
        query_alternativas = query_alternativas.where(
            (
                (
                    (alternativas.institucion == "Municipalidad")
                    & (alternativas.id_pregunta == 4)
                    & (alternativas.institucion_id.isnull())
                )
                | ((alternativas.id_pregunta != 4) & (alternativas.institucion_id.isnull()))
            )
            | (alternativas.institucion_id.like(f"%[{oae_id}]%"))
        )

    # Filtro para pregunta de RSH - id 109
    # query_alternativas = query_alternativas.where(
    #     alternativas.institucion_id.isnull() |
    #     alternativas.institucion_id.like(f"%{oae_id}%")
    # )

    # Filtro s/ ajustes de marcha Blanca
    # Bloquear nivel 4 para el tipo de registro “procedimiento administrativo derivado de función común (no genera trámite) ( backend)
    # TODO: Bloquear quiere decir que no vaya esa pregunta o que se ponga gris en el front
    if tipo_registro == "PA":
        query_alternativas = query_alternativas.where(alternativas.id_alternativa != 87)

    # logger.info("######################################")
    # logger.info("############## QUERY modificada ########################")
    # logger.info(query_alternativas.get_sql())

    set_alternativas = execute_query(query_alternativas, many=True)  # Traer las alternativas
    preguntas_habilitadas = fetch_preguntas_habilitadas(oae_id)

    # Normalización, si es que el retorno es None
    preguntas_habilitadas = {"preguntas_habilitadas": {}} if preguntas_habilitadas is None else preguntas_habilitadas

    # Agrupar por secciones
    items_pregunta = __agrupar_secciones(
        set_preguntas=set_preguntas,
        set_alternativas=set_alternativas,
        preguntas_habilitadas=preguntas_habilitadas,
        status_pa=status_pa,
        perfil_id=perfil_id,
        oae=oae_id,
    )

    if header_pa is not None:
        header_pa.update({"preguntas": items_pregunta})
        retval = json.dumps(header_pa, cls=DateTimeEncoder)  # Solo normalización de fechas
        return json.loads(retval)
    else:
        return {"preguntas": items_pregunta}


# PERMISSION CONSTANTS
EN_PROCESO = "En proceso"
RECHAZO_AUTORIDAD = "Rechazado por la autoridad"
HABILITADO_SGD = "Habilitado por la SGD"
EN_VALIDACION_AUTORIDAD = "En validación por la autoridad"


def _check_edit_form_allowed_by_permission(profile_id, status_pa, profile_state_admin) -> dict:
    """
    Determinar si las preguntas de un PA estan habilitadas en base a:
    - Perfil
    - Estado del registro
    - estado del periodo (Admin)

    Retorna:
    { edit: bool }
    """
    # logger.info('Chequeando si el perfil esta habilitado para editar el formulario')
    # logger.info(f'Profile ID: {profile_id}')
    # logger.info(f'Status PA: {status_pa}')
    # logger.info(f'Profile State Admin: {profile_state_admin}')

    conditions = {
        PERFIL_ADMIN_ID: {
            "Borrado": {
                "edit": False,
            },
            "Pendiente": {
                "edit": True,
            },
            "Completado": {
                "edit": True,
            },
            "default": {
                "edit": True,  # Caso no hay profile_state_admin
            },
        },
        PERFIL_CTD_ID: {
            "Borrado": {
                "edit": False,
            },
            "Pendiente": {
                "edit": True if profile_state_admin in [EN_PROCESO, RECHAZO_AUTORIDAD, HABILITADO_SGD] else False,
            },
            "Completado": {
                "edit": True if profile_state_admin in [EN_PROCESO, RECHAZO_AUTORIDAD, HABILITADO_SGD] else False,
            },
            "default": {
                "edit": False,
            },
        },
        PERFIL_AI_ID: {
            "Borrado": {
                "edit": False,
            },
            "Pendiente": {
                "edit": True if profile_state_admin in [EN_PROCESO, RECHAZO_AUTORIDAD, HABILITADO_SGD] else False,
            },
            "Completado": {
                "edit": True if profile_state_admin in [EN_PROCESO, RECHAZO_AUTORIDAD, HABILITADO_SGD] else False,
            },
            "default": {
                "edit": False,
            },
        },
        PERFIL_EDITOR_ID: {
            "Borrado": {
                "edit": False,
            },
            "Pendiente": {
                "edit": True if profile_state_admin in [EN_PROCESO, RECHAZO_AUTORIDAD, HABILITADO_SGD] else False,
            },
            "Completado": {
                "edit": True if profile_state_admin in [EN_PROCESO, RECHAZO_AUTORIDAD, HABILITADO_SGD] else False,
            },
            "default": {
                "edit": False,
            },
        },
    }

    if profile_id in conditions:
        condition = conditions[profile_id]
        if status_pa in condition:
            return condition[status_pa]
        else:
            return condition["default"]
    else:
        return conditions[PERFIL_EDITOR_ID]["default"]  # Default condition for profileID not found


def _check_edicion_pregunta_habilitada(pregunta_id: int, edit_allowed: bool, preguntas_habilitadas: list) -> bool:
    # logger.info('Accediento a _check_edicion_pregunta_habilitada.')
    # logger.info(f'Pregunta ID: {pregunta_id}')
    # logger.info(f'Edit allowed: {edit_allowed}')
    # Si no es Admin, si el periodo esta cerrado, si el pa esta eliminado
    if not edit_allowed:
        # logger.info(f'edit_allowed: {edit_allowed}. Retornando False.')
        return False

    # Antes de buscar la lista de preguntas habilitadas, ver si el periodo está cerrado.
    # Caso: periodo cerrado pero es Admin
    if len(preguntas_habilitadas) == 0:
        # logger.info(f'No hay preguntas habilitadas.')
        if edit_allowed:
            return True
        return False

    # Si la pregunta no esta en preguntas_habilitadas (Fetch del modulo Admin)
    if pregunta_id not in preguntas_habilitadas:
        # logger.info(f'Pregunta {pregunta_id} no esta en habilitadas. Retornando False.')
        return False

    # logger.info(f'Pregunta {pregunta_id} esta habilitada. Retornando True.')
    return True


def __agrupar_secciones(
    set_preguntas, set_alternativas, preguntas_habilitadas: dict, perfil_id: int, oae: int, status_pa: str = None
):
    """
    Prepara el objeto completo del formulario. Preguntas con sus alternativas.

    Una de sus funciones es determinar si las preguntas de un PA estan habilitadas:
    - Si es Admin, se le permite editar el formulario de todas maneras
    - Si el PA tiene estado 'Eliminado', se inhabilitan las preguntas
    """
    # logger.info(f'Agrupando secciones. PA con estado: {status_pa}\n')

    try:
        # logger.info(f'Periodo esta abierto? {preguntas_habilitadas.get("periodo_abierto", "No se encuentra")}')

        # logger.info(f'Set preguntas: {set_preguntas} \n')
        # Agrupar por secciones
        secciones = {}
        for seccion in set_preguntas:
            secciones.update({seccion["seccion"]: []})
        # logger.info(f'Secciones: {secciones} \n')

        check_periodos = fetch_preguntas_habilitadas(oae)
        profile_state_admin = check_periodos.get("estado", "No encontrado. Tomando default.")

        # Determinar si se le permite editar el formulario
        edit_form_allowed = _check_edit_form_allowed_by_permission(
            profile_id=perfil_id, status_pa=status_pa, profile_state_admin=profile_state_admin
        )
        edit_form_allowed_bool = edit_form_allowed.get("edit", False)

        # logger.info(f'Edit form allowed: {edit_form_allowed_bool}')

        for pregunta in set_preguntas:  # Todas las preguntas del form
            # Agregar datos complemtantarios en cada sección. Este caso, las peguntas
            pregunta["acciones"] = __content_to_json(pregunta, "acciones")

            # Arma la estructura de la pregunta
            record = dict([(name, pregunta[name]) for name in COL_KEYS_PREGUNTAS])

            # Actualizar campo 'habilitada' (determina si se puede responder)
            is_habilitada = _check_edicion_pregunta_habilitada(
                pregunta_id=pregunta["id_pregunta"],
                edit_allowed=edit_form_allowed_bool,
                preguntas_habilitadas=preguntas_habilitadas["preguntas_habilitadas"],
            )
            # logger.info(f'Pregunta habilidata: {is_habilitada}')

            edit_by_access = is_allowed_by_access(perfil_id, accesos, DbConnector)
            # logger.info(f'Pregunta habilidata by access: {edit_by_access}')

            record.update({"habilitada": is_habilitada and edit_by_access})

            # Filtrar solo las alternativas de la pregunta
            group_alternativas = [
                dict([(name, alt[name]) for name in keys_alternativas if len(alt) > 0])
                for alt in set_alternativas
                if alt["id_pregunta"] == pregunta["id_pregunta"]
            ]

            # Normalizacion json de las alternativas
            __normalize_accciones(group_alternativas)

            if len(group_alternativas) > 0:
                record.update({"alternativas": group_alternativas})
            else:
                record.update({"alternativas": []})

            secciones[pregunta["seccion"]].append(record)
        return [{k: v} for k, v in secciones.items()]

    except Exception as e:
        logger.exception(f"Error al crear estructura: {e}")
        raise


def __content_to_json(field, campo):
    try:
        data = field[campo]
        # logger.info(f'Dato: {data}')
        return json.loads(data) if data is not None and data != "" else {}
    except Exception:
        logger.error(f"Datos inconcistentes en campo: {campo} value: {data}")
        return {}


def __normalize_accciones(group_alternativas):
    for a in group_alternativas:
        accion = a["acciones"]
        try:
            a["acciones"] = json.loads(accion) if accion is not None and accion != "" else {}
        except JSONDecodeError:
            logger.warning(f'Se ha encotrado una accion mal formada o nula: "{accion}"')


def update_procedimiento_administrativo(cursor, id_pregunta, id_procedimiento, respuesta):
    """
    Actualiza los campos que son obligatorios en el procedimiento administrativo.

    Campos actualizables:
    - Nombre del PA
    - Descripcion del PA
    """

    procedimientos = Table("procedimiento_administrativo", schema=schema)

    flag_editable = False
    try:
        query_procedimiento = Query.update(procedimientos)

        if id_pregunta == 2:  # ID pregunta 2: Nombre del PA
            # logger.info(f'Actualizando nombre del PA')
            flag_editable = True
            query_procedimiento = query_procedimiento.set(
                procedimientos.nombre_proceso_administrativo, respuesta["metadata"].get("texto_libre", "")
            )
        elif id_pregunta == 3:  # ID pregunta 3: Descripcion del PA
            # logger.info(f'Actualizando descripcion del PA')
            flag_editable = True
            query_procedimiento = query_procedimiento.set(
                procedimientos.descripcion, respuesta["metadata"].get("texto_libre", "")
            )

        if flag_editable:
            query_procedimiento = query_procedimiento.where(procedimientos.id == id_procedimiento)
            # logger.info(f'Query update procedimiento: {query_procedimiento.get_sql()}')
            cursor.execute(query_procedimiento.get_sql())

    except Exception as e:
        logger.exception(f"Error al actualizar los campos del procedimiento administrativo: {e}")
        return {"error": str(e)}


def update_fecha_procedimiento_administrativo(cursor, id_procedimiento, fecha_actualizacion, rut_modificacion=None):
    try:
        procedimientos = Table("procedimiento_administrativo", schema=schema)
        query_procedimiento = (
            Query.update(procedimientos)
            .set(procedimientos.fecha_actualizacion, Parameter("%s"))
            .set(procedimientos.rut_modificacion, Parameter("%s"))
            .where(procedimientos.id == Parameter("%s"))
            .returning(procedimientos.fecha_actualizacion, procedimientos.rut_modificacion)
        )
        cursor.execute(
            query_procedimiento.get_sql(),
            (fecha_actualizacion, rut_modificacion, id_procedimiento),
        )
        row = cursor.fetchone()

        fecha_guardada = None
        rut_guardado = None
        if row:
            fecha_guardada = row.get("fecha_actualizacion")
            rut_guardado = row.get("rut_modificacion")

        resultado = {
            "success": True,
            "fecha_actualizacion": fecha_guardada,
        }
        if rut_modificacion is not None:
            resultado["rut_modificacion"] = rut_guardado
        return resultado
    except Exception as e:
        logger.error(f"Error al actualizar fecha de procedimiento: {e}")
        return {"success": False, "error": str(e)}


def get_fecha_procedimiento_administrativo(cursor, id_procedimiento):
    """Fecha de actualización que ya tiene el procedimiento, sin modificarla (guardado de un Administrador)."""
    try:
        query_procedimiento = (
            Query.from_(procedimientos)
            .select(procedimientos.fecha_actualizacion)
            .where(procedimientos.id == id_procedimiento)
        )
        cursor.execute(query_procedimiento.get_sql())
        row = cursor.fetchone()
        return {"success": True, "fecha_actualizacion": row["fecha_actualizacion"] if row else None}

    except Exception as e:
        logger.exception("Error al obtener fecha de procedimiento")
        return {"error": str(e)}


def get_ids_preguntas_by_type(id_procedimiento: int) -> list:
    """
    Retorna una lista con IDs de la tabla preguntas.
    Las preguntas que tengan el mismo tipo de 'aplicacion' (PA, PT, TR)
    que el tipo de registro/procedimiento.
    """
    # logger.info('Ingresando a get_ids_preguntas_by_type')
    # logger.info(f'Id procedimiento: {id_procedimiento}')

    # Selecciona el tipo de procedimiento en base al id_procedimiento
    query_tipo_procedimiento = (
        Query.from_(procedimientos).select("tipo_procedimiento").where(procedimientos.id == id_procedimiento)
    )

    try:
        result = execute_query(query_tipo_procedimiento, many=False)
        # logger.info(result)
        if result is not None:
            # Guarda el valor de la query
            aplicacion = tipo_procedimiento_from_row(result)
            # logger.info('Se encontró el tipo de aplicacion segun el id_procedimiento')
            if not aplicacion:
                logger.error(f"No se puede obtener información del procedimiento {id_procedimiento}")
                raise IncompatibleData("No se ha podido recuperar información")
        else:
            return []

        # Selecciona los ids de las preguntas
        query_pregunta = Query.from_(preguntas).select("id_pregunta")
        # Selecciona las preguntas segun su tipo de 'aplicacion'
        query_pregunta = __preguntas_where_builder(aplicacion, query_pregunta)
        # logger.info(query_pregunta.get_sql())
        result_pregunta = execute_query(query_pregunta, many=True)
        # execute_query devuelve RealDictRow: item[0] lanza KeyError
        ids = [pregunta_id_from_row(item) for item in result_pregunta or []]
        return [item for item in ids if item is not None]
    except Exception:
        logger.exception(f"Error en get_ids_preguntas_by_type() para el procedimiento {id_procedimiento}")
        return []


def actualiza_estado_formulario(cursor, id_procedimiento, is_complete):
    """
    Actualiza el estado del formulario en base a la pregunta 1.
    """
    # logger.info('Ingresando a actualiza_estado_formulario()')
    try:
        if is_complete:
            # logger.info("Formulario estado completado")
            query_procedimiento = (
                Query.update(procedimientos)
                .set(procedimientos.estado, "Completado")
                .where((procedimientos.id == id_procedimiento) & (procedimientos.estado == "Pendiente"))
            )

            cursor.execute(query_procedimiento.get_sql())
            return True
        elif not is_complete:
            query_procedimiento = (
                Query.update(procedimientos)
                .set(procedimientos.estado, "Pendiente")
                .where((procedimientos.estado == "Completado") & (procedimientos.id == id_procedimiento))
            )
            # logger.info(query_procedimiento.get_sql())
            cursor.execute(query_procedimiento.get_sql())
            return False
    except Exception as e:
        logger.error(f"Error al actualizar fecha de procedimiento: {e}")
        return {"error": str(e)}


COLS_INSERT_RESPUESTAS = [
    respuestas.id_procedimiento,
    respuestas.id_pregunta,
    respuestas.id_alternativa,
    respuestas.metadata,
    respuestas.texto_libre,
    respuestas.rut_creador,
    respuestas.fecha_creacion,
    respuestas.fecha_actualizacion,
    respuestas.indice,
    respuestas.index_alternativa,
]


def save_respuestas(formulario: List[Dict], id_procedimiento: int, rut: int, perfil_id: int, oae_id: int):
    """
    :param formulario: Estructura que viene desde front.
    :param id_procedimiento: Identificador del proceso administrativo.
    """
    # logger.info(f"Ingreso a la función: save_respuestas: {id_procedimiento}")
    # logger.info(f"Data del formulario: {formulario}")

    if not formulario:
        raise IncompatibleData("El form provisto a la función no contiene datos.")

    try:
        lista_ids_preguntas_a_modificar = get_ids_preguntas_by_type(id_procedimiento=id_procedimiento)
        # logger.info("preguntas a modificar son {}".format(lista_ids_preguntas_a_modificar))
        if not lista_ids_preguntas_a_modificar:
            # Sin la lista se borrarían todas las respuestas sin insertar ninguna.
            logger.error("save_respuestas: sin preguntas para el tipo de registro, no se guarda")
            return {"error": "No se pudieron obtener las preguntas del registro"}

        with DbConnector(return_cursor=True) as cursor:
            id_preguntas_modificadas = []
            id_preguntas_no_modificadas = []

            try:
                cursor.execute("BEGIN")
                # Obtiene el codigo_procedimiento de la primera entrada de data
                is_complete = formulario[0].get("is_complete", False)
                # logger.info(id_procedimiento)
                # Antes de eliminar, revisar si hay cambios en los canales digitales. La purga de transacciones
                # va después del COMMIT: usa otra conexión y el ROLLBACK no la desharía.
                canales_cambiaron = check_digital_channels(cursor, formulario, id_procedimiento)

                # Se borran las respuestas en la misma transacción que los INSERT,
                # así un error posterior también revierte el borrado.
                delete_query = Query.from_(respuestas).delete().where(respuestas.id_procedimiento == id_procedimiento)
                cursor.execute(delete_query.get_sql())

                for respuesta in formulario:
                    id_pregunta = respuesta["id_pregunta"]
                    rut_creador = respuesta["rut_creador"]
                    indice_pregunta = 1 if "indice" not in respuesta else respuesta["indice"]
                    # TODO: fecha_creacion, vendria del front
                    fecha_creacion = respuesta.get("fecha_creacion")
                    if fecha_creacion:
                        # Parse fecha_creacion from %Y-%m-%d %H:%M:%S to TIME_FORMAT
                        fecha_creacion = datetime.strptime(fecha_creacion, "%Y-%m-%d %H:%M:%S").strftime(TIME_FORMAT)
                    else:
                        fecha_creacion = datetime.now(santiagoTz).strftime(TIME_FORMAT)
                    fecha_update = datetime.now(santiagoTz).strftime(TIME_FORMAT)

                    # Si id_pregunta no está en la lista_ids_preguntas_a_modificar,
                    # salta al siguiente ciclo. Este es un doble check
                    if id_pregunta not in lista_ids_preguntas_a_modificar:
                        id_preguntas_no_modificadas.append(id_pregunta)
                        continue
                    else:
                        id_preguntas_modificadas.append(id_pregunta)

                    metadata = respuesta["metadata"]
                    if id_pregunta == 3 or id_pregunta == 61:
                        texto_libre = re.sub(r"[\n\r]+", " ", metadata["texto_libre"])
                    else:
                        texto_libre = metadata["texto_libre"]

                    id_alternativas_escogidas = metadata["id_alternativas_escogidas"]
                    # logger.info(f'Alternativas escogidas: {id_alternativas_escogidas}')
                    metadata = json.dumps(respuesta["metadata"])

                    # TODO aqui existe una validacion de id_alternativas
                    # if not id_alternativas_escogidas:
                    #     id_alternativas_escogidas = [None]

                    for id_alternativa in id_alternativas_escogidas:
                        index_alternativa = obtener_index_alternativa(id_alternativa)

                        query_respuesta = (
                            Query.into(respuestas)
                            .columns(COLS_INSERT_RESPUESTAS)
                            .insert(
                                # Actual values
                                id_procedimiento,
                                id_pregunta,
                                id_alternativa,
                                metadata,
                                texto_libre,
                                rut_creador,
                                fecha_creacion,
                                fecha_update,
                                indice_pregunta,
                                index_alternativa,
                            )
                            .on_conflict("id_procedimiento")
                        )
                        query_respuesta = query_respuesta.on_conflict("id_pregunta")
                        query_respuesta = query_respuesta.on_conflict("indice")
                        query_respuesta = query_respuesta.on_conflict("index_alternativa")
                        query_respuesta = query_respuesta.do_update("id_alternativa")
                        query_respuesta = query_respuesta.do_update("metadata")
                        query_respuesta = query_respuesta.do_update("texto_libre")
                        query_respuesta = query_respuesta.do_update("fecha_actualizacion")
                        # Ejecuta la consulta de inserción o actualización de la respuesta
                        cursor.execute(query_respuesta.get_sql())

                        # Actualiza los campos de la tabla procedimiento_administrativo
                        update_procedimiento_administrativo(cursor, id_pregunta, id_procedimiento, respuesta)

                if id_preguntas_no_modificadas:
                    logger.warning(
                        f"save_respuestas {id_procedimiento}: preguntas fuera del tipo de registro, "
                        f"no se guardan: {id_preguntas_no_modificadas}"
                    )
                if not id_preguntas_modificadas:
                    cursor.execute("ROLLBACK")
                    logger.error(
                        f"save_respuestas {id_procedimiento}: ninguna respuesta pertenece al registro, no se guarda"
                    )
                    return {"error": "Ninguna respuesta pertenece al registro"}

                # Si todas las operaciones se realizan correctamente, se compromete la transacción
                cursor.execute("COMMIT")
                # logger.info("Guardo de respuestas correcto")
                # Antes que los pasos siguientes: corren fuera de la transacción y, si fallan, el cambio de
                # canales ya quedó guardado y la planilla igual debe volver a cargarse.
                if canales_cambiaron:
                    _purge_transactions(oae_id=oae_id, rut=rut, perfil_id=perfil_id)
                actualiza_estado_formulario(cursor, id_procedimiento, is_complete)

                # Actualizamos la fecha del procedimiento administrativo, salvo que guarde un Administrador:
                # sus cambios no cuentan como actualización del registro y se devuelve la fecha que ya tenía.
                if perfil_id == PERFIL_ADMIN_ID:
                    resultado_fecha = get_fecha_procedimiento_administrativo(cursor, id_procedimiento)
                else:
                    resultado_fecha = update_fecha_procedimiento_administrativo(
                        cursor, id_procedimiento, fecha_update, rut_modificacion=rut
                    )
                fecha_actualizacion = resultado_fecha.get("fecha_actualizacion")

                # logger.info("Ejecucion de función de procedimientos digitales")
                ejecutar_funcion_chequeo_digital(cursor, id_procedimiento)

                # Si se pudieron insertar o actualizar las respuestas, devuelve Success
                return {
                    "success": f"""id_preguntas modificadas: {str(id_preguntas_modificadas)} |
                       id_preguntas que no pertencen a este formulario
                       (no modificadas): {str(id_preguntas_no_modificadas)}""",
                    "fecha_actualizacion": fecha_actualizacion.isoformat() if fecha_actualizacion else None,
                }

            except Exception as e:
                cursor.execute("ROLLBACK")
                logger.exception(f"Error al guardar respuestas {e}")
                return {"error": str(e)}
    except Exception as e:
        logger.exception(f"error {e}")
        return {"error": str(e)}


def check_digital_channels(cursor, formulario: List[Dict], id_procedimiento: int) -> bool:
    """
    Esta función tiene como objetivo hacer un check especificamente sobre la pregunta Nro 27
    (tipos de canales digitales) que tiene el procedimiento. Si hay un cambio de estos canales,
    entonces las transacciones deben volver a cargarse.

    Devuelve True si la selección de canales cambió. No purga: quien llama debe hacerlo recién
    cuando el guardado quedó confirmado (ver save_respuestas).

    respuesta: es una lista con las respuestas a actualizar o guardar.
            Las respuestas trae las alternativas. Debería comprobar las
            respuestas que vienen conlas respuestas que hay en la base de
            dato. La metadata
    """
    # logger.info("Checking: eliminar transacciones.")
    id_pregunta_canales = obtener_id_pregunta_canales()
    # logger.info(f"id_pregunta_canales = {id_pregunta_canales}")
    answer_iter = filter(lambda answer: answer["id_pregunta"] == id_pregunta_canales, formulario)
    try:
        # Se espera que solo haya un item que cumpla la condición.
        respuesta = next(answer_iter)
        new_selected_alternatives = sorted(respuesta["metadata"]["id_alternativas_escogidas"])
        # logger.info(" ##new_selected_alternatives ##")
        # logger.info(new_selected_alternatives)
    except StopIteration:
        logger.info("No hay preguntas relacionadas")
        new_selected_alternatives = []

    # question_id = respuesta["id_pregunta"]
    # Seleccionar el valor actual de los datos de la respuesta.
    sql = Query.from_(respuestas).select(respuestas.id_alternativa, procedimientos.id_institucion)
    sql = sql.join(procedimientos).on(respuestas.id_procedimiento == procedimientos.id)
    sql = sql.where(respuestas.id_procedimiento == id_procedimiento)
    sql = sql.where(respuestas.id_pregunta == id_pregunta_canales)

    # logger.info(" ## SQL DE BUSQUEDA ##")
    # logger.info(sql.get_sql())

    cursor.execute(sql.get_sql())
    sql_result = cursor.fetchall()

    # logger.info(" ##sql_result ##")
    # logger.info(sql_result)
    # logger.info(f"sql_result: {sql_result}\n")

    old_selection = [record["id_alternativa"] for record in sql_result]
    old_selection.sort()
    # logger.info(f'Old ordenado: {old_selection}')
    # Si los largos son diferentes, entonces hay uno de mas o uno
    # de menos, son distintos. El orden no importa
    # o
    # todos los items de la vieja seleccion, estan en los nuevos,
    # no hay cambios a pesar del orden

    # logger.info(f'alternativas_antiguas_id: {old_selection} | alternativas_nuevas_id: {new_selected_alternatives}')

    return sorted(old_selection) != sorted(new_selected_alternatives)


def obtener_institucionid_por_pa(pa_id):
    # logger.info(f'### Función que obtiene el institucion id utilizando el pa_id: {pa_id}')

    with DbConnector(return_cursor=True) as cursor:
        query_canal = (
            Query.from_(procedimientos).select(procedimientos.id_institucion).where(procedimientos.id == pa_id)
        )
        cursor.execute(query_canal.get_sql())
        resultado = cursor.fetchone()
        # logger.info(f'Institucion id: {resultado}')
    return resultado["id_institucion"]


def get_nombre_modificacion_pa(id_procedimiento: int) -> str | None:
    sql = """
        SELECT NULLIF(TRIM(CONCAT_WS(' ', u.nombres, u.apellidos)), '') AS nombre_completo
        FROM cpat.procedimiento_administrativo pa
        LEFT JOIN cpat.usuarios u ON u.rut = pa.rut_modificacion
        WHERE pa.id = %s
    """
    with DbConnector(return_cursor=True) as cursor:
        cursor.execute(sql, (int(id_procedimiento),))
        row = cursor.fetchone()

    if not row:
        return None

    if isinstance(row, dict):
        nombre = row.get("nombre_completo")
    else:
        nombre = row[0]

    return nombre or None


def institucion_de_pa(id_procedimiento: int) -> dict | None:
    """
    Institución del PA, su padre y datos básicos: {id_institucion, padre, estado, codigo_procedimiento}, o None si no existe.
    """
    query = (
        Query.from_(procedimientos)
        .join(instituciones)
        .on(instituciones.id == procedimientos.id_institucion)
        .select(
            procedimientos.id_institucion,
            instituciones.padre,
            procedimientos.estado,
            procedimientos.codigo_procedimiento,
        )
        .where(procedimientos.id == id_procedimiento)
    )
    with DbConnector(return_cursor=True) as cursor:
        cursor.execute(query.get_sql())
        return cursor.fetchone()


def puede_ver_pa(perfil: int | None, oae: int | None, institucion: dict) -> bool:
    """
    Administrador e Invitado General ven cualquier institución; el Invitado Ministerial, su ministerio
    (oae) y las instituciones hijas (padre == oae); el resto, solo su institución.
    perfil y oae vienen de los headers, que el hook de app.py valida contra las asignaciones de quien llama.
    """
    if perfil in (PERFIL_ADMIN_ID, PERFIL_INVITADO_GENERAL_ID):
        return True
    if oae is None:
        return False
    if perfil == PERFIL_INVITADO_MINISTERIAL_ID:
        return oae in (institucion["id_institucion"], institucion["padre"])
    return institucion["id_institucion"] == oae


def puede_eliminar_pa(perfil: int | None, oae: int | None, oae_path: int, institucion: dict) -> bool:
    """
    El Administrador elimina en cualquier institución; el resto, solo PAs de su institución (header oae),
    y el oae del path debe ser el mismo: remove_procedimiento lo usa para purgar transacciones.
    """
    if perfil == PERFIL_ADMIN_ID:
        return True
    if oae is None:
        return False
    return institucion["id_institucion"] == oae and oae_path == oae


def puede_editar_pa(perfil: int | None, oae: int | None, id_institucion: int) -> bool:
    """
    El Administrador edita en cualquier institución; el resto, solo PAs de su institución (header oae).
    """
    if perfil == PERFIL_ADMIN_ID:
        return True
    if oae is None:
        return False
    return int(id_institucion) == int(oae)


def info_institucion(oae_id: int) -> dict | None:
    query = (
        Query.from_(instituciones)
        .select(instituciones.id.as_("id_institucion"), instituciones.padre)
        .where(instituciones.id == oae_id)
    )
    with DbConnector(return_cursor=True) as cursor:
        cursor.execute(query.get_sql())
        return cursor.fetchone()


def get_result_respuestas(id_procedimiento: int) -> list:
    query_respuestas = Query.from_(respuestas).select(*COLS_SELECT_RESPUESTAS)
    query_respuestas = query_respuestas.where(respuestas.id_procedimiento == id_procedimiento)
    # logger.info(f"Query para traer las respuestas: {query_respuestas.get_sql()}")
    result_respuestas = execute_query(query_respuestas, many=True)
    return result_respuestas


def get_all_respuestas(id_procedimiento):
    """
    Trae todas las respuestas asociadas a un PA en base a su ID.
    Lista vacía es [] (no None): el GET debe ser 200 para que el SPA cargue el esquema.
    """
    # logger.info(f'get_all_respuestas del registro: {id_procedimiento}')
    try:
        pa_id = int(id_procedimiento)
    except (TypeError, ValueError):
        return []

    result_respuestas = get_result_respuestas(id_procedimiento=pa_id)
    # logger.info(f"result_respuestas: {result_respuestas}")

    if not result_respuestas:
        return []

    lista_ids_preguntas = get_ids_preguntas_by_type(id_procedimiento=pa_id) or []
    # logger.info(f"lista_ids_preguntas: {lista_ids_preguntas}")

    try:
        result_list = []
        for row in result_respuestas:
            pregunta_id = pregunta_id_from_row(row)
            if lista_ids_preguntas and pregunta_id not in lista_ids_preguntas:
                continue
            mapped = map_respuesta_row(row)
            if mapped is not None:
                result_list.append(mapped)
        # logger.info(f"result_list: {result_list}")
        return result_list
    except Exception as e:
        logger.exception(f"Error al preparar las respuestas: {e}")
        return []


@cache(cache=redis_cache, key="id_procedimiento", invalidate=True)
def change_pa_status_procedimiento(id_procedimiento: int, perfil_id: int, rut: int, oae_id: int):
    """
    Cambia el estado del procedimiento administrativo de Eliminado a Pendiente (Restaurar).
    Solo lo performa el Admin.

    :param id_procedimiento: El identificador numerico del PA.
    """
    # logger.info(f'Cambiando estado del PA {id_procedimiento}')

    rut_is_admin_ctd_editor = perfil_id in [PERFIL_ADMIN_ID, PERFIL_CTD_ID, PERFIL_EDITOR_ID, PERFIL_AI_ID]

    if not rut_is_admin_ctd_editor:
        raise NotAdminError(f"El perfil {perfil_id} no está habilitado para realizar esta acción.")

    query = (
        Query.update(procedimientos)
        .set(procedimientos.estado, "Pendiente")
        .set(procedimientos.fecha_actualizacion, datetime.now(santiagoTz).strftime(TIME_FORMAT))
        .set(procedimientos.fecha_eliminacion, None)
        .where(procedimientos.id == id_procedimiento)
        .returning("id")
    )

    # logger.info(f'Query para cambiar estado de PA: {query.get_sql()}')
    with DbConnector(return_cursor=True) as cursor:
        try:
            cursor.execute(query.get_sql())
            result = cursor.fetchone()
            if result is not None:
                # logger.info(f'El estado del PA ha sido cambiado exitosamente.')
                _search_transactional_channels(oae_id, rut, perfil_id, id_procedimiento)
                return f"El estado del PA {result['id']} ha sido cambiado"
            # logger.info(f'El estado del PA NO ha sido cambiado.')
        except Exception as e:
            cursor.execute("ROLLBACK")
            logger.exception(f"No se puedo cambiar el estado del PA {id_procedimiento}: {e}")


def verificar_registros(oae: int) -> bool:
    """
    Verifica si los registros de una OAE en
    la base de datos estan en
    estado 'Completado'
    """
    # logger.info(f'Verificando registros de OAE {oae}')
    with DbConnector(return_cursor=True) as cursor:
        query = Query.from_(procedimientos).select(procedimientos.estado).where(procedimientos.id_institucion == oae)

        # logger.info(f'Query para verificar registros: {query.get_sql()}')
        cursor.execute(query.get_sql())
        result = cursor.fetchall()
        if result != []:
            # logger.info("Retornando resultados")
            return all(record["estado"] == "Completado" for record in result)
        return False


def consulta_notificaciones(identificador, tipo):
    """
    Esta funcion busca todos los procedimientos administrativos
    que cuentan con codigo_procedimiento y que han respondido la pregunta
    de la sección Notificaciones.
    """
    # logger.info(f'Ingresando a la funcion consulta_notificaciones la cual consulta datos desde fuera de CPAT '
    # f'\nVerificando id de institucion {identificador}')

    with DbConnector(return_cursor=True) as cursor:
        query_oae_id = Query.from_(instituciones).select(
            instituciones.id, instituciones.codigo, instituciones.descripcion
        )
        # por codigo o por id
        if tipo == "id":
            query_oae_id = query_oae_id.where(instituciones.id == identificador)
        else:
            query_oae_id = query_oae_id.where(instituciones.codigo == identificador)

        # logger.info(f'Query para obtener OAE_ID: {query_oae_id.get_sql()}')
        cursor.execute(query_oae_id.get_sql())
        data = cursor.fetchone()

        if data is None:
            return "Institución no encontrada", 0
        oae = data[0]
        codigo = data[1]
        descripcion = data[2]
        # logger.info(f'El oae id es : {oae}')

        case_estado = (
            Case()
            .when(procedimientos.estado.isin(["Pendiente", "Completado"]) & (procedimientos.activo == True), "Vigente")
            .else_("No Vigente")
        )

        query_select = (
            Query.from_(respuestas)
            .select(
                respuestas.id_pregunta,
                respuestas.id_alternativa,
                procedimientos.id.as_("id_interno_procedimiento"),
                procedimientos.codigo_procedimiento,
                procedimientos.nombre_proceso_administrativo,
                alternativas.labels.as_("respuesta"),
                alternativas.id_preguntas_hijas,
                case_estado,
            )
            .orderby("id_pregunta", order=Order.desc)
            .join(procedimientos, JoinType.left)
            .on(procedimientos.id == respuestas.id_procedimiento)
            .join(alternativas, JoinType.left)
            .on(
                (respuestas.id_alternativa == alternativas.id_alternativa)
                & (respuestas.id_pregunta == alternativas.id_pregunta)
            )
            .join(instituciones, JoinType.left)
            .on(instituciones.id == procedimientos.id_institucion)
            .where(
                (respuestas.id_pregunta.isin([36, 37, 73, 74]))
                & (procedimientos.id_institucion == oae)
                & (procedimientos.codigo_procedimiento.isnotnull())
            )
        )

        # logger.info(f'Recuperando datos de notificaciones asociados a la OAE {oae}')
        cursor.execute(query_select.get_sql())
        # logger.info(f'Query a ejecutar {query_select}')
        resultado = cursor.fetchall()
        # logger.info(f'Los datos de la query : {resultado}')

        if not resultado:
            return {"codigo_institucion": codigo, "id": oae, "institucion": descripcion, "procedimientos": []}, 1

        resultado_json = procesar_notificaciones(resultado)
        metadata_json = consulta_datos_institucion(oae)
        notificaciones = merge_resultado(resultado_json, str(metadata_json))

        return notificaciones, 1


def consulta_notificaciones_(param, tipo):

    query_base_ins = """Select id, codigo, descripcion from cpat.instituciones"""

    query_base_pa = """Select
        codigo_registro as codigo_procedimiento,
        estado_registro estado,
        nombre as nombre_proceso_administrativo,
        id_tipo_usuario,
        tipo_usuario,
        tipo_registro,
        tipo_registro_descripcion,
        to_char(fecha_creacion, 'DD/MM/YYYY HH24:MI') as fecha_creacion,
        to_char(fecha_actualizacion, 'DD/MM/YYYY HH24:MI') as fecha_actualizacion,
        to_char(fecha_fin_vigencia, 'DD/MM/YYYY HH24:MI') as fecha_fin_vigencia,
        etapas_notificaciones
        from cpat.v_registros_codificador
        where codigo_registro is not null
        and notificaciones_practicadas = 'Sí'"""

    if tipo == "id":
        query_base_ins += " where id = %s"
        query_base_pa += " and id_oae = %s order by codigo_procedimiento asc"
    elif tipo == "codigo_oae":
        query_base_ins += " where codigo = %s"
        query_base_pa += " and codigo_oae = %s order by codigo_procedimiento asc"
    else:
        return "tipo no corresponde", 0

    with DbConnector(return_cursor=True) as cursor:
        cursor.execute(query_base_ins, (param,))
        data_institucion = cursor.fetchone()

        if not data_institucion:
            return "establecimiento no encontrado", 0

        cursor.execute(query_base_pa, (param,))
        procedimientos = []

        for item in cursor:
            procedimientos.append(
                {
                    "codigo_procedimiento": item["codigo_procedimiento"],
                    "estado": item["estado"],
                    "nombre_proceso_administrativo": item["nombre_proceso_administrativo"],
                    "id_tipo_usuario": item["id_tipo_usuario"],
                    "tipo_usuario": item["tipo_usuario"],
                    "id_tipo_registro": item["tipo_registro"],
                    "tipo_registro": item["tipo_registro_descripcion"],
                    "fecha_creacion": item["fecha_creacion"],
                    "fecha_actualizacion": item["fecha_actualizacion"],
                    "fecha_eliminacion": item["fecha_fin_vigencia"],
                    "notificaciones": item["etapas_notificaciones"] or [],
                }
            )

        data = {
            "codigo_institucion": data_institucion["codigo"],
            "id": data_institucion["id"],
            "institucion": data_institucion["descripcion"],
            "procedimientos": procedimientos,
        }

    return data, 1


def consulta_datos_institucion(oae) -> dict:
    """
    Esta funcion obtiene los datos de una institucion

    Parameters:
    oae (int): The ID of the institution.

    Returns:
    dict: A dictionary containing the institution's data.

    Raises:
    Exception: If an error occurs while fetching the data from the database.
    """

    # logger.info(f'Verificando metadata de la institucion {oae}')

    try:
        with DbConnector(return_cursor=True) as cursor:
            query_oae_id = (
                Query.from_(instituciones)
                .select(
                    instituciones.id,
                    instituciones.descripcion.as_("nombre_institucion"),
                    instituciones.codigo.as_("codigo_institucion"),
                )
                .where(instituciones.id == oae)
            )

            # logger.info(f'Query para obtener datos de la institucion: {query_oae_id.get_sql()}')
            cursor.execute(query_oae_id.get_sql())
            data_oae = cursor.fetchone()
            # logger.info(f'Los datos de institucion : {data_oae}')
            data_json = procesar_data_json(data_oae)
            return data_json
    except Exception as e:
        logger.error(f"Error fetching data for institution {oae}: {e}")
        raise


def procesar_notificaciones(resultados):
    """
    Esta funcion procesa los datos que provienen de la
    funcion consulta_notificaciones
    y los convierte en json
    """

    nombres_columnas = [
        "id_pregunta",
        "id_alternativa",
        "id_interno_procedimiento",
        "codigo_procedimiento",
        "nombre_proceso_administrativo",
        "respuesta",
        "id_preguntas_hijas",
        "estado",
    ]

    df = pd.DataFrame(resultados, columns=nombres_columnas)

    # Reemplaza los corchetes en la columna 'columna_con_corchetes' con una cadena vacía
    df["id_preguntas_hijas"] = df["id_preguntas_hijas"].str.replace("[", "").str.replace("]", "")
    tabla = tabulate(df, headers="keys", tablefmt="pretty", showindex=False)
    # logger.info(tabla)

    # Utiliza replace para reemplazar los valores en blanco con NaN
    df["id_preguntas_hijas"].replace("", pd.NA, inplace=True)

    # Convertir los id de preguntas hijas en entero
    df["id_preguntas_hijas"] = df["id_preguntas_hijas"].apply(lambda x: int(x) if pd.notna(x) else x)

    # Dividir dataframe

    # Utiliza dropna para eliminar las filas que contienen NaN en la columna id_preguntas_hijas, estas corresponden a las etapas
    df_etapa = df.dropna(subset=["id_preguntas_hijas"], inplace=False)
    # logger.info('----- Dataframe de etapa -----')
    tabla = tabulate(df_etapa, headers="keys", tablefmt="pretty", showindex=False)
    # logger.info(tabla)

    df_respuestas = df[df["id_preguntas_hijas"].isna()]
    # logger.info('----- Valores de respuesta -----')
    tabla = tabulate(df_respuestas, headers="keys", tablefmt="pretty", showindex=False)
    # logger.info(tabla)

    # Merge de ambos dataframes
    df = pd.merge(
        df_etapa,
        df_respuestas,
        how="left",
        left_on=["id_interno_procedimiento", "id_preguntas_hijas"],
        right_on=["id_interno_procedimiento", "id_pregunta"],
    )
    tabla = tabulate(df, headers="keys", tablefmt="pretty", showindex=False)
    # logger.info(f'----- Resultado MERGE -----')
    # logger.info(tabla)

    columnas = ["codigo_procedimiento_x", "nombre_proceso_administrativo_x", "estado_x", "respuesta_x", "respuesta_y"]

    df = df[columnas]
    df = df.rename(
        columns={
            "codigo_procedimiento_x": "codigo_procedimiento",
            "nombre_proceso_administrativo_x": "nombre_proceso_administrativo",
            "estado_x": "estado",
            "respuesta_x": "etapa",
            "respuesta_y": "medio",
        }
    )

    # Se añade columna tipo
    df["tipo"] = "Notificación"

    # Agrupar los datos por codigo, nombre de procedimiento y estado
    grouped_data = (
        df.groupby(["codigo_procedimiento", "nombre_proceso_administrativo", "estado"])
        .apply(
            lambda x: x.drop(["codigo_procedimiento", "nombre_proceso_administrativo", "estado"], axis=1).to_dict(
                orient="records"
            )
        )
        .reset_index(name="notificaciones")
    )

    # Convertir dataframe en Json
    resultado_json = grouped_data.to_json(orient="records")

    # logger.info(resultado_json)
    return resultado_json


def procesar_data_json(metadata_oae):
    """
    Funcion que convierte la metadata en formato json
    """

    metadata_json = {"id": metadata_oae[0], "institucion": metadata_oae[1], "codigo_institucion": metadata_oae[2]}
    return metadata_json


def merge_resultado(resultado_json, metadata_json):
    """
    Funcion que recibe dos archivos json, el primero tiene los datos de notificaciones de una oae,
    el segundo recibe datos de la institucion solicitante
    """

    # Reemplaza las comillas simples por comillas dobles
    metadata_json = metadata_json.replace("'", '"')
    resultado_json = resultado_json.replace("'", '"')

    metadata = json.loads(metadata_json)
    notificaciones = json.loads(resultado_json)

    metadata["procedimientos"] = notificaciones

    return metadata


def obtener_index_alternativa(alternativa: int) -> bool:
    """
    Obtiene el index asociado a una alternativa
    """
    # logger.info(f'Ingresando a calcular el index_alternativa: {alternativa}')
    with DbConnector(return_cursor=True) as cursor:
        query = (
            Query.from_(alternativas).select(alternativas.index_alt).where(alternativas.id_alternativa == alternativa)
        )

        cursor.execute(query.get_sql())
        result = cursor.fetchone()
        # logger.info(f"Retornando index_alternativa: {result}")

        return result["index_alt"]
        # return result[0]


def ejecutar_funcion_chequeo_digital(cursor, id_procedimiento):
    try:
        query = f"SELECT cpat.f_chequeo_digital({id_procedimiento})"
        cursor.execute(query)
        return {"success": True}
    except Exception as e:
        logger.error(f"Error al ejecutar funcion de f_chequeo_digital - ({id_procedimiento}): {e}")
        return {"error": str(e)}


def chequear_periodo_institucion(perfil_id, oae_id):
    """
    Verfica que la institución haya cerrado el periodo
    """
    fecha_actual = datetime.now(santiagoTz).strftime("%Y-%m-%d %H:%M:%S")

    # logger.info(f'fecha_actual f_chequear_periodo_institucion: {fecha_actual}')

    with DbConnector(return_cursor=True) as cursor:
        query = f"SELECT cpat.f_chequear_periodo_institucion({perfil_id},{oae_id},'{fecha_actual}')"
        cursor.execute(query)
        result = cursor.fetchone()

    # logger.info(f'result de f_chequear_periodo_institucion: {result}')
    return result.get("f_chequear_periodo_institucion", 0)


def verificar_existencia_pa(nombre_pa, institucion_id, procedimiento_id=None):
    """
    Verifica existencia de procedimiento administrativo por nombre y institución
    """
    # logger.info('Accediendo a: verificar_existencia_prodecimiento_administrativo()')

    query = (
        Query.from_(procedimientos)
        .select(fn.Count("*"))
        .where(fn.Lower(procedimientos.nombre_proceso_administrativo) == nombre_pa.lower())
        .where(procedimientos.activo == True)
        .where(procedimientos.estado.isin(["Completado", "Pendiente"]))
        .where(procedimientos.id_institucion == institucion_id)
    )

    if procedimiento_id is not None:
        query = query.where(procedimientos.id.notin([procedimiento_id]))

    # logger.info(query.get_sql())

    with DbConnector(return_cursor=True) as cursor:
        cursor.execute(query.get_sql())
        result = cursor.fetchone()

    if result is not None:
        if result["count"] > 0:
            # logger.info('Ya existe un procedimiento ingresado con ese nombre')
            return result["count"]
            # return result[0]
        else:
            # logger.info('No existe un procedimiento ingresado con ese nombre')
            return result["count"]
            # return result[0]
    else:
        # logger.info('Ha ocurrido un error en la ejecución query')
        return 1
        # return result


def obtener_registro_codificador(id_pa):
    """
    Obtiene los datos de un PA desde la vista cpat.v_registros_codificador para integrar con el codificador
    """
    query = (
        "SELECT id_oae, codigo_oae, numero_oae, id_registro, codigo_registro, id_codificador, "
        "padre_codificador, codigo_rnt, nombre, tipo_registro, tipo_registro_descripcion, estado_registro, "
        "area_responsable, cargo_responsable, numero_ley, url_ley, otras_fuentes_normativas, otras_fuentes, "
        "pago_asociado, otros_pagos, tipo_usuario, url_inicio, url_ficha_chileatiende, "
        "notificaciones_practicadas, etapas_notificaciones, fecha_creacion, fecha_actualizacion, "
        "fecha_fin_vigencia, estado_modificacion_registro from cpat.v_registros_codificador "
        "where id_registro = %s"
    )
    with DbConnector(return_cursor=True) as cursor:
        cursor.execute(query, (id_pa,))
        return cursor.fetchone()


def crear_codigo_codificador(id_pa, nombre_pa=None):
    try:
        item_pa = obtener_registro_codificador(id_pa)
        codigo = item_pa["codigo_registro"]
        if not codigo:
            data_auditoria = {
                "pa_id": item_pa["id_registro"],
                "detalle": "No se generó el código, integración no realizada",
                "codigo_estado": 500,
            }
            auditoria_integracion_codificador(data_auditoria)

        url_codificador = os.getenv("URL_GESTOR_CODIGO") + "/admin/codificacion/31/codigo"
        data = create_body_data_endpoint(item_pa, (codigo.split("-"))[2], "crear")
        endpoint = IntegracionCodificador(endpoint=url_codificador, priv_key=os.getenv("KEY_GESTOR_CODIGO"))
        endpoint.set_url("/agregar")
        response, status_code = endpoint.pull_nuevo_codigo(json.dumps(data))

        if status_code == 200:
            id_codificador = response["id"]
            padre_codificador = response["padre"]
            actualizar_pa_con_codificador(
                [
                    {
                        "id": item_pa["id_registro"],
                        "id_codificador": id_codificador,
                        "padre_codificador": padre_codificador,
                    }
                ]
            )
            data_auditoria = {
                "pa_id": item_pa["id_registro"],
                "detalle": json.dumps({"id_codificador": id_codificador, "padre_codificador": padre_codificador}),
                "codigo_estado": status_code,
            }
            auditoria_integracion_codificador(data_auditoria)
        else:
            data_auditoria = {
                "pa_id": item_pa["id_registro"],
                "detalle": str(response)[0:1000],
                "codigo_estado": status_code,
            }
            auditoria_integracion_codificador(data_auditoria)
    except Exception as e:
        logging.info(f"Error en crear_codigo_codificador(): {e}")


def modificar_codigo_codificador(id_pa):
    """
    Informa al codificador la modificación de datos de un PA (endpoint /{codigo_registro}/modificar)
    """

    try:
        item_pa = obtener_registro_codificador(id_pa)

        if item_pa is None:
            return

        codigo_registro = item_pa["codigo_registro"]
        if codigo_registro is None or item_pa["id_codificador"] is None:
            return

        url_codificador = os.getenv("URL_GESTOR_CODIGO") + "/admin/codificacion/31/codigo"
        endpoint = IntegracionCodificador(endpoint=url_codificador, priv_key=os.getenv("KEY_GESTOR_CODIGO"))
        endpoint.set_url(f"/{codigo_registro}/modificar")
        data = create_body_data_endpoint(item_pa, codigo_registro, "modificar")
        response, status_code = endpoint.pull_nuevo_codigo(json.dumps(data))

        if status_code == 200:
            detalle = "Actualizado Correctamente"
        else:
            detalle = f"Actualización Fallida - {str(response)}"[0:1000]
        auditoria_integracion_codificador(
            {"pa_id": item_pa["id_registro"], "detalle": detalle, "codigo_estado": status_code}
        )
    except Exception as e:
        logging.info(f"Error en modificar_codigo_codificador(): {e}")


def eliminar_codigo_codificador(id_pa):
    """
    Informa al codificador la eliminación de vigencia de un PA (endpoint /{codigo_registro}/eliminarVigencia)
    """

    try:
        item_pa = obtener_registro_codificador(id_pa)

        if item_pa is None:
            return

        codigo_registro = item_pa["codigo_registro"]
        if codigo_registro is None or item_pa["id_codificador"] is None:
            return

        url_codificador = os.getenv("URL_GESTOR_CODIGO") + "/admin/codificacion/31/codigo"
        endpoint = IntegracionCodificador(endpoint=url_codificador, priv_key=os.getenv("KEY_GESTOR_CODIGO"))
        endpoint.set_url(f"/{codigo_registro}/eliminarVigencia")

        data = create_body_data_endpoint(item_pa, codigo_registro, "eliminar")
        response, status_code = endpoint.pull_nuevo_codigo(json.dumps(data))
        if status_code == 200:
            detalle = "Eliminado Correctamente"
        else:
            detalle = f"Eliminación Fallida - {str(response)}"[0:1000]

        auditoria_integracion_codificador(
            {"pa_id": item_pa["id_registro"], "detalle": detalle, "codigo_estado": status_code}
        )
    except Exception as e:
        logging.info(f"Error eliminar_codigo_codificador(): {e}")


def avisar_codificador(id_pa, eliminar=False):
    """
    Job RQ: informa al codificador la modificación (y, si corresponde, la eliminación) de un PA.
    Va en un solo job para que eliminar llegue siempre después de modificar.
    """
    modificar_codigo_codificador(id_pa)
    if eliminar:
        eliminar_codigo_codificador(id_pa)


def obtiene_correlativo_para_codificador(oae_id):
    """
    Obtiene el ultimo codigo de PA de cada OAE
    """

    last_pa_code_query = "SELECT * from cpat.f_max_correlativo_pa(%s)"

    with DbConnector(return_cursor=True) as cursor:
        cursor.execute(last_pa_code_query, (oae_id,))
        last_pa_code = cursor.fetchall()

    if last_pa_code[0]["f_max_correlativo_pa"] is None:
        return []
    return last_pa_code[0]["f_max_correlativo_pa"]


def actualizar_pa_con_codificador(update_processes: list):
    """
    Inserta los códigos de Procedimiento Administrativo en la columna codigo_procedimiento de la tabla procedimiento_administrativo.
    """
    with DbConnector(return_cursor=True) as cursor:
        for process in update_processes:
            # Actualiza el registro correspondiente con el valor concatenado
            update_query = (
                Query.update(procedimientos)
                .set(procedimientos.id_codificador, process["id_codificador"])
                .set(procedimientos.padre_codificador, process["padre_codificador"])
                .where(
                    procedimientos.id == process["id"]
                )  # Suponiendo que el índice corresponde al ID del registro en la base de datos
            )
            cursor.execute(update_query.get_sql())


def auditoria_integracion_codificador(data_auditoria):
    """
    Inserta los códigos de Procedimiento Administrativo en la columna codigo_procedimiento de la tabla procedimiento_administrativo.
    """
    COLS_AUDITORIA = ["pa_id", "detalle", "codigo_estado", "fecha_creacion"]

    query = (
        Query.into(auditoria)
        .columns(*COLS_AUDITORIA)
        .insert(
            data_auditoria["pa_id"],
            data_auditoria["detalle"],
            data_auditoria["codigo_estado"],
            datetime.now(santiagoTz).strftime(TIME_FORMAT),
        )
        .returning("id")
    )

    # logger.info(query.get_sql())
    try:
        with DbConnector(return_cursor=True) as cursor:
            cursor.execute(query.get_sql())
            result = cursor.fetchone()
    except (IntegrityError, UniqueViolation) as e:
        logger.exception(
            "Error de integridad, posiblemente debido a una restricción de clave foránea. Detalles: %s", str(e)
        )
    except DataError as e:
        logger.exception("Error de datos, posiblemente debido a tipos de datos incompatibles. Detalles: %s", str(e))


def generate_cod_pa_by_id_institutions(id_institucion, tipo_registro):
    try:
        with DbConnector(return_cursor=True) as cursor:
            query_instituciones = (
                "select concat(split_part(i.codigo::text, '-'::text, 2), "
                "split_part(i.codigo::text, '-'::text, 3)) AS numero_oae "
                "from cpat.instituciones i where id = %s"
            )
            cursor.execute(query_instituciones, (id_institucion,))
            data_numero_oae = cursor.fetchone()
            if not data_numero_oae:
                return None

            numero_oae = data_numero_oae["numero_oae"]
            correlativo = obtiene_correlativo_para_codificador(id_institucion)
            codigo = "{:05}".format(correlativo + 1)
            codigo_procedimiento = f"{tipo_registro}-{numero_oae}-{codigo}"
            return codigo_procedimiento

    except Exception as e:
        logger.exception(f"Error en generación de codigo_procedimiento {e}")
        return None
