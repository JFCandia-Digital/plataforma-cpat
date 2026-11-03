import logging
import psycopg2
import psycopg2.extras
from pypika import Query, Table
from backend.shared.db_connector.connector import DbConnector, Cache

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
            self.db_target_session_attrs = (
                os.getenv("TARGET_SESSION_ATTRS")
                or os.getenv("DB_TARGET_SESSION_ATTRS")
                or "read-write"
            )
            self.db_port = os.getenv('DB_PORT','5432')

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


def execute_query(query, many=False):
    if query is None or type(query) is str:
        raise DBConnectorException(f"La debe ser un objeto Pypika, no un {type(query)}")

    with DbConnector(return_cursor=False) as conn:
        with conn.cursor() as cursor:
            error = False
            try:
                logger.debug(query.get_sql())
                cursor.execute(query.get_sql())
                return cursor.fetchall() if many else cursor.fetchone()
            except ProgrammingError:
                logger.exception("Error en exceute_query")
                raise DBConnectorException(f"Consulta SQL no es valida: {query.get_sql()}")
            except Exception:
                logger.exception(f"execute_query: {query.get_sql()}")
            finally:
                if error:
                    conn.rollback()


class CacheDecoratorException(Exception):
    pass


def cache(cache: Cache, key, data_type=str, invalidate=False):
    def decorator(func):
        def wrapper(*args, **kwargs):
            logger.debug(args)
            if len(kwargs.items()) == 0:
                raise CacheDecoratorException(f"""El parametro "key" ({key}) debe ser especificado en la funcion como Keyword \
                                              argument, positional arguments no son validos {func}""")
            cache_result = None
            logger.debug(kwargs)
            logger.debug(kwargs[key])
            if key in kwargs:
                if invalidate:
                    logger.debug("Invalidando key")
                    cache.remove(kwargs[key])
                elif data_type == str:
                    cache_result = cache.get(kwargs[key])
                elif data_type == dict:
                    cache_result = cache.get_dict(kwargs[key])
                elif data_type == list:
                    cache_result = cache.get_list(kwargs[key])
                else:
                    raise CacheDecoratorException(
                        f"Tipo de dato invalido: {data_type}. Solo se permite: str, dict o list "
                    )

            if cache_result is not None:
                logger.debug("Cache hit")
                return cache_result
            r = func(*args, **kwargs)
            if invalidate:
                return r

            if type(r) != data_type:
                raise CacheDecoratorException(f"Tipo de dato invalido: {type(r)}, se ha especificado {data_type} ")
            if data_type == str:
                cache.set(kwargs[key], r)
            elif data_type == dict:
                cache.set_dict(kwargs[key], r)
            elif data_type == list:
                cache.set_list(kwargs[key], r)
            return r

        return wrapper

    return decorator
