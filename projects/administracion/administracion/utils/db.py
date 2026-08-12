import logging
import os
import psycopg2
import psycopg2.extras

logging.info(f'Inicializando modulo: {__name__}')


class DbConnector():
    def __init__(self):
        self._connection = None
        logging.info('Inicializando administrador de conexiones')
        self.db_host = os.getenv('DB_HOST')
        self.db_database = os.getenv('DB_DATABASE')
        self.db_username = os.getenv('DB_USER')
        self.db_password = os.getenv('DB_PASS')
        #Parametros opcionales
        self.db_target_session_attrs = os.getenv('TARGET_SESSION_ATTRS', 'read-write')
        self.db_port = os.getenv('PORT', 5432)

    def __enter__(self):
        try:
            if not self._connection:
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
            else:
                logging.info('Retornando conexión abierta')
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
