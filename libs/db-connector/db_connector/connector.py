import logging
import os, json
import psycopg2
import redis
import psycopg2.extras
from redis.exceptions import DataError

REDIS_HOST=os.getenv('REDIS_HOST','cpat-redis')
REDIS_PORT=os.getenv('REDIS_PORT',6379)

logger = logging.getLogger(__name__)

class DbConnector():
    def __init__(self, params=None, return_cursor=False, **_kwargs):
        """Misma firma que el conector local de los microservicios."""
        self._connection = None
        self._cursor = None
        self.return_cursor = bool(return_cursor)
        logger.info('Inicializando administrador de conexiones')
        self.database_url = os.getenv('DATABASE_URL')
        self.db_host     = os.getenv('DB_HOST')
        self.db_database = os.getenv('DB_DATABASE')
        self.db_username = os.getenv('DB_USER')
        self.db_password = os.getenv('DB_PASS')
        #Parametros opcionales
        self.db_target_session_attrs = os.getenv('TARGET_SESSION_ATTRS', 'read-write')
        self.db_port = os.getenv('PORT', 5432)
        if isinstance(params, dict):
            self.db_host = params.get('HOST', self.db_host)
            self.db_database = params.get('DATABASE', self.db_database)
            self.db_username = params.get('USERNAME', self.db_username)
            self.db_password = params.get('PASSWORD', self.db_password)
            self.db_port = params.get('PORT', self.db_port)

    def __enter__(self):
        try:
            if not self._connection:
                if self.database_url:
                    self._connection = psycopg2.connect(
                        self.database_url,
                        cursor_factory=psycopg2.extras.DictCursor
                    )
                else:
                    self._connection = psycopg2.connect(
                        host=self.db_host,
                        port = self.db_port,
                        database=self.db_database,
                        user=self.db_username,
                        password=self.db_password,
                        cursor_factory=psycopg2.extras.DictCursor,
                    )
                self._connection.autocommit = True
                self._cursor = self._connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        except:
            logger.exception('Error al crear la conexion de base de datos')
            raise
        else:
            logger.debug('Retornando conexión')
            if self.return_cursor:
                return self._cursor
            return self

    @property
    def rowcount(self):
        return self._cursor.rowcount if self._cursor is not None else 0

    @property
    def connection(self):
        return self._connection

    def execute(self, query, vars=None):
        self._cursor.execute(query, vars)
        return self  

    def fetchall(self):
        return self._cursor.fetchall()

    def fetchone(self):
        return self._cursor.fetchone()
        
    def cursor(self):
        return self._cursor

    def __exit__(self, type, value, traceback):
        try:
            if self._cursor:
                self._cursor.close()
                self._cursor = None
            if self._connection:
                self._connection.close()
                self._connection = None
            else:
                logger.warning('')
        except:
            logger.exception('Error al cerrar la conexion de base de datos')
        else:
            logger.info('La conexión se ha cerrado correctamente')


class Cache(object):

    def __init__(self,host,port,ttl=60,bd=1):
        self.r   = redis.Redis(host=host, port=port, db=bd ,decode_responses=True,)
        self.ttl = ttl

    def set(self,key,value):
        logger.warning(type(value))
        try:
            self.r.setex(key,self.ttl,value)
        except Exception:
            logger.exception(f'Entradas : {key} -> {value}')

    def get(self,key):
        try:
            if key is None:
                return None 
            return self.r.get(key)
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

    def set_dict(self,key,data : dict):
        try:
            value = json.dumps(data, default=str)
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
