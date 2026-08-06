import redis
import logging
import os, json
import psycopg2
import psycopg2.extras
from redis.exceptions import DataError

REDIS_HOST=os.getenv('REDIS_HOST','redis')
REDIS_PORT=os.getenv('REDIS_PORT',6379)


class DbConnector():
    def __init__(self):
        self._connection = None
        logging.info('Inicializando administrador de conexiones')
        self.database_url = os.getenv('DATABASE_URL')
        self.db_host      = os.getenv('DB_HOST')
        self.db_database  = os.getenv('DB_DATABASE')
        self.db_username  = os.getenv('DB_USER')
        self.db_password  = os.getenv('DB_PASS')
        #Parametros opcionales
        self.db_target_session_attrs = os.getenv('TARGET_SESSION_ATTRS', 'read-write')
        self.db_port = os.getenv('PORT', 5432)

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
            logging.exception('Error al crear la conexion de base de datos')
            raise
        else:
            logging.debug('Retornando conexión')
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
                logging.warning('')
        except:
            logging.exception('Error al cerrar la conexion de base de datos')
        else:
            logging.info('La conexión se ha cerrado correctamente')

