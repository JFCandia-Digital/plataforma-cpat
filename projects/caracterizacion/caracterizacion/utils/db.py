import logging
import psycopg2
import psycopg2.extras
from pypika import Query, Table
import os, redis, json
from redis.exceptions import DataError
from db_connector.connector import DbConnector

logger = logging.getLogger(__name__)

from psycopg2 import OperationalError, ProgrammingError

class DBConnectorException(Exception):
    pass

"""
class DbConnector(object):

    key_values = [ 'HOST', 'PASSWORD', 'DATABASE','USERNAME']

    def __init__(self, params=None,return_cursor=False):

        logger.debug(params)

        self._connection = None
        self._cursor= None
        self.return_cursor = return_cursor

        if params is not None:
            result = [ x for x in self.key_values  if x not in params.keys() ]

            if len(result) > 0:
                raise DBConnectorException(f'Faltan los siguientes valores: {result}')
            logger.info('Inicializando administrador de conexiones')
            self.db_host = params['HOST']
            self.db_database = params['DATABASE']
            self.db_username = params['USERNAME']
            self.db_password = params['PASSWORD']
            #Parametros opcionales
            self.db_target_session_attrs = params['TARGET_SESSION_ATTRS'] if 'TARGET_SESSION_ATTRS' in params else 'read-write'
            self.db_port = params['PORT'] if 'PORT' in params else 5432
        else:
            self.db_host = os.getenv('DB_HOST')
            self.db_database = os.getenv('DB_DATABASE')
            self.db_username = os.getenv('DB_USER')
            self.db_password = os.getenv('DB_PASS')
            self.db_target_session_attrs = os.getenv('DB_TARGET_SESSION_ATTRS','read-write')
            self.db_port = os.getenv('DB_PORT','5432')

        logger.debug(f'Parametros de conexion: {self.__dict__}')

    def __enter__(self):
        
        try:
            if self._connection is None:

                self._connection = psycopg2.connect(
                    host=self.db_host,
                    port = self.db_port,
                    database=self.db_database,
                    user=self.db_username,
                    password=self.db_password,
                    cursor_factory=psycopg2.extras.DictCursor
                )
                self._connection.autocommit = True

        except OperationalError:
            logger.exception('Error al crear la conexion de base de datos')
            raise
        else:
            logger.debug('Retornando conexión')
            if self.return_cursor:
                self._cursor = self._connection.cursor()
                return self._cursor
            return self._connection


    def __exit__(self, type, value, traceback):
        try:
            if self._cursor is not None:
                self._cursor.close()
                self._cursor = None
            if self._connection is not None:
                self._connection.close()
                self._connection = None
            else:
                logger.warning('')
        except OperationalError:
            logger.exception('Error al cerrar la conexion de base de datos')
"""

def execute_query(query ,many=False):
    if query is None or type(query) is str:
        raise DBConnectorException(f'La debe ser un objeto Pypika, no un {type(query)}')
    
    with DbConnector(return_cursor=False) as conn:
        with conn.cursor() as cursor:
            error = False
            try:
                logger.debug(query.get_sql())
                cursor.execute(query.get_sql())
                return cursor.fetchall() if many else cursor.fetchone()
            except ProgrammingError:
                logger.exception('Error en exceute_query')
                raise DBConnectorException(f'Consulta SQL no es valida: {query.get_sql()}')
            except Exception:
                logger.exception(f'execute_query: {query.get_sql()}')
            finally:
                if error:
                    conn.rollback()


class Cache(object):

    def __init__(self, host: str,port: int, ttl: int=60, bd=1):
        #https://realpython.com/python-redis
        self.r = redis.Redis(host=host, port=port, db=bd ,decode_responses=True,)
        self.ttl = ttl


    def set(self,key,value):
        # logger.debug(value)
        
        try:
            self.r.setex(key,self.ttl,value)
        except Exception:
            logger.exception(f'Entradas : {key} ->')

    def set_dict(self,key,data : dict):

        try:
            value = json.dumps(data)
            self.r.setex(key,self.ttl,value)
        except DataError:
            logger.exception(f'Error al perocesar clave: {key}')
    
    def get_dict(self,key):
        
        try:
            value = self.r.get(key)
            if value is None:
                return None
            return json.loads(value)
        except DataError:
            logger.exception(f'Error al perocesar clave: {key}')
        except TypeError:
            logger.exception('Error de tipo')

    def get_list(self,key):

        try:
            value = self.r.get(key)
            if value is not None:
                data = json.loads(value)
                return data['lista']
            return None
        except (DataError, TypeError):
            logger.exception(f'Error al perocesar clave: {key}')
            return None


    def set_list(self,key,value):
        logger.warning(type(value))
        if type(value) is list:
            value = json.dumps({ 'lista' : value })
        else:
            logger.warning(f'Valor Key: {key}, es de tipo {type(value)}')
        try:
            self.r.setex(key,self.ttl,value)
        except DataError:
            logger.exception(f'Error al perocesar clave: {key}')

    def get(self,key):
        try:
            if key is None:
                return None 
            value =  self.r.get(key)
            return value
        except Exception:
            logger.exception(f'Problemas para recuperar el Id {key}')
            return None

    def remove(self,key):
        try:
            self.r.delete(key)
            return key
        except Exception:
            logging.exception(f'Error al remover clave {key}')
            return None

    def get_or_set(self,key,func):
        value = self.get(key)
        if value is None:
            value = func()
            self.set(key,value)
        return value


class CacheDecoratorException(Exception):
    pass

def cache(cache : Cache, key , data_type = str ,  invalidate=False):
    def decorator(func):
        def wrapper(*args,**kwargs):
            logger.debug(args)
            if len(kwargs.items())==0:
                raise CacheDecoratorException(f"""El parametro "key" ({key}) debe ser especificado en la funcion como Keyword \
                                              argument, positional arguments no son validos {func}""")
            cache_result = None
            logger.debug(kwargs)
            logger.debug(kwargs[key])
            if key in kwargs:
                if invalidate:
                    logger.debug('Invalidando key')
                    cache.remove(kwargs[key])
                elif data_type == str:
                    cache_result = cache.get(kwargs[key])
                elif data_type == dict:
                    cache_result = cache.get_dict(kwargs[key])
                elif data_type == list:
                    cache_result = cache.get_list(kwargs[key])
                else:
                    raise CacheDecoratorException(f'Tipo de dato invalido: {data_type}. Solo se permite: str, dict o list ')
                
            if cache_result is not None:
                logger.debug('Cache hit')
                return cache_result
            r = func(*args,**kwargs)
            if invalidate:
                return r
            
            if type(r) != data_type:
                raise CacheDecoratorException(f'Tipo de dato invalido: {type(r)}, se ha especificado {data_type} ')
            if data_type == str:
                cache.set(kwargs[key],r)
            elif data_type == dict:
                cache.set_dict(kwargs[key],r)
            elif data_type == list:
                cache.set_list(kwargs[key],r)
            return r

        return wrapper
    return decorator