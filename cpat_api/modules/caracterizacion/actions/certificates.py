from cpat_api.modules.caracterizacion.utils.db import execute_query, Cache
from pypika import Query, Table, Order
from pypika import PostgreSQLQuery as Query
from typing import Union
import json, logging, os, requests
from werkzeug.exceptions import UnprocessableEntity

logger = logging.getLogger(__name__)

######  TABLES  ###### 
schema = 'cpat'
certicados = Table('certificados', schema=schema)
instituciones = Table('instituciones', schema=schema)
procedimientos_administrativos = Table('procedimiento_administrativo', schema=schema)

TIMEOUT =os.getenv("RNT_TIMEOUT",15)

cache = Cache(os.getenv('REDIS_HOST'),os.getenv('REDIS_PORT'),ttl=180,bd=10)


def get_certificados(cod_institucion: Union[str, None] = None) -> dict:
    """
    Obtiene los certificados de una institucion en la base de datos local.

    Si cod_institucion es None, devuleve todas las instituciones.

    Busca segun el codigo de institucion (XX-YYYY-NNNNN).
    """
    logger.info("Ingresando a get_certificados()")
    logger.info(f"institucion_code tiene codigo: {isinstance(cod_institucion, str)}")
    
    cache_key = f'certificados_{cod_institucion}'
    cached_data = cache.get_dict(cache_key)
    
    if cached_data:
        logger.info("Cache Hit")
        return cached_data

    if cod_institucion == None:
        logger.info('Consultando por instituciones')
        # Devolver todas las instituciones
        rows_keys = ['codigo_institucion', 'institucion']
        query = (
            Query.from_(certicados)
            .select( certicados.institucion,
                    certicados.codigo_institucion
        ) )
        query = query.orderby(certicados.institucion, order=Order.asc)

    else:
        # Devolver los certificados de una oae
        logger.info('Consultando por certificados')
        rows_keys = ['codigo_tramite', 'certificado']
        query = (
            Query.from_(certicados)
            .select( certicados.certificado,
                    certicados.codigo_tramite )
            .where(certicados.codigo_institucion == cod_institucion)
        )
        query = query.orderby(certicados.certificado, order=Order.asc)

    result = execute_query(query, many=True)

    retval = { row[rows_keys[0]] : row[rows_keys[1]] for row in result }
    if len(retval) == 0:
        logger.info(f"No se encontraron certificados para la institucion {cod_institucion}")

    logger.info("Restornando el resultado de la consulta")
    cache.set_dict(cache_key, retval)
    
    return retval


def get_procedimientos(id_institucion: Union[int, None] = None, id_procedimiento_actual: Union[int, None] = None, institucion_code: Union[int, None] = None) -> dict:
    '''
    Retorna el nombre del o los PAs de una OAE en base al
    ID alfanumerico de la institucion. 

    - Si el id_institucion viene vacio, retorno sin PAs.
    - Si id_procedimiento viene vacio, trae todos los PAs de todas las instituciones 
    menos la seleccionada
    - Excluye el procedimiento que recibe por parámetros.
    '''
    default_dict = { '0': "No se encontraron procedimientos registrados" }
    logger.info('Ingresando a la funcion get_procedimiento()')

    if not ( id_institucion and id_procedimiento_actual) and not institucion_code:
        raise UnprocessableEntity

    cache_key = f"procedimientos_{id_institucion}_{institucion_code}_{id_procedimiento_actual}"

    result = cache.get_dict(cache_key)

    if result is not None:
        logger.info('Cache hit get_procedimiento')
        numeric_keys = { int(key): value for key, value in result.items() }
        return numeric_keys
    
    
    if id_institucion:
        # Traer los registros actuales de la institucion actual por id. Pregunta 64.
        query = (
            Query.from_(procedimientos_administrativos)
                .select(procedimientos_administrativos.id,
                        procedimientos_administrativos.nombre_proceso_administrativo)
                .where( procedimientos_administrativos.id_institucion == id_institucion )
                .where( procedimientos_administrativos.id != id_procedimiento_actual )
                .where( procedimientos_administrativos.estado.isin(['Pendiente', 'Completado']) )
        )
    else:
        # Traer los registros de otra institucion a traves de su codigo alfanumerico. Pregunta 98.
        query = (
            Query.from_(procedimientos_administrativos)
                .select(procedimientos_administrativos.id,
                        procedimientos_administrativos.nombre_proceso_administrativo)
            .join(instituciones)
            .on( procedimientos_administrativos.id_institucion == instituciones.id )
            .where( instituciones.codigo == institucion_code )
            .where( procedimientos_administrativos.estado.isin(['Pendiente', 'Completado']) )
        )
    
    query = query.orderby(procedimientos_administrativos.nombre_proceso_administrativo)

    try:
        result = execute_query(query,many=True)
        logger.debug(f'Result de la query:\n{result}')

        if len(result) == 0:
            logger.info('No se han encontrado PAs para la OAE.')
        
        retval = { row['id'] : row['nombre_proceso_administrativo'] for row in result }
        logger.debug(f'Retval:\n{retval}')

        cache.set_dict(cache_key, retval)

        logger.info(f'Retornando resultados encontrados')
        return retval 
    except Exception as e:
        logger.exception(f'Error al obtener procedimientos: {e}')
        return default_dict


def get_instituciones_organismo(id_institucion: int, option_proveedor: str = None):
    """
    Busca en la api externa los certificados que la institucion utiliza.
    En base al id de la institucion, se busca el codigo institucion de la tabla instituciones

    codigo_intitucion : es el 'organismo' el cual se busca en la api externa
    """

    query = Query.from_(instituciones).select(
        instituciones.codigo
        ).where( 
            instituciones.id == id_institucion )
    
    result = execute_query(query)

    if not result:
        logger.warning(f'No se encontró institucion con el id: {id_institucion}')
        return []

    codigo_institucion = result['codigo']

    if type(codigo_institucion) is not str:
        logger.debug('Corrigiendo tipo de dato')
        codigo_institucion = str(codigo_institucion)

    url_services = os.getenv("ORG_CERTIFICATES_INTEGRATION_ENDPOINT", "https://apidatos.digital.gob.cl/pisee_catalogo_servicio")
    querystring = { "organismo": codigo_institucion }

    response = requests.get(url_services,params=querystring)
    logger.info(f"Status Response apidatos: {response.status_code}")

    if response.status_code != 200:
        logger.error(f"Error al solicitar los datos al servicio RNT PISEE. <{response.status_code}>: {response.content}")
        return []
    
    response_dict = json.loads(response.content)
    logger.info(f"____ Response dict get_instituciones_organismo: {response_dict}")

    normalized_data = normalized_data_option(response_dict, option_proveedor)

    logger.info(f"\nNORMALIZED DATA: {normalized_data}")
    return normalized_data

def normalized_data_option(input_data: dict, option_proveedor: str = None) -> list:
    '''
    Normaliza la respuesta del servicio
    En base a la opcion, retorna los proveedores o los servicios
    '''
    normalized_data = []
    providers_dict = {}

    for item in input_data.get("consumidor", []):
        provider_id = item.get("ProveedorID")
        provider_nombre = item.get("ProveedorNombre")
        service_nombre = item.get("ServicioNombre")
        service_descripcion = item.get("ServicioDescripcion")

        if provider_id not in providers_dict:
            providers_dict[provider_id] = {
                "provedorId": provider_id,
                "provedorNombre": provider_nombre,
                "servicios": [],
            }

        providers_dict[provider_id]["servicios"].append(
            {
                "servicioNombre": service_nombre,
                "servicioDescripcion": service_descripcion,
            }
        )

    if option_proveedor:
        normalized_data = [ 
                    {  
                    'key' : servicio['servicioNombre'],
                    'value': servicio['servicioDescripcion']
                 } for servicio in providers_dict[option_proveedor]["servicios"]
                ]

        return normalized_data


    normalized_data = [ 
                    {  
                    'key' : providers_dict[item]['provedorId'] ,
                    'value': providers_dict[item]['provedorNombre'] 
                 } for item in providers_dict 
                ]

    return normalized_data
