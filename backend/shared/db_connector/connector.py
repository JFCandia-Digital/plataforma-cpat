# Pool + Cache en el conector: un solo gunicorn no abre TCP a RDS en cada request.
import logging
import os
import json
import psycopg2
import redis
import psycopg2.extras
from psycopg2.pool import ThreadedConnectionPool, PoolError
from redis.exceptions import DataError

REDIS_HOST = os.getenv("REDIS_HOST", "cpat-redis")
REDIS_PORT = os.getenv("REDIS_PORT", 6379)

logger = logging.getLogger(__name__)

_pg_pools = {}
_pg_pools_pid = None
_redis_pools = {}


def _env_int(name, default):
    raw = os.getenv(name)
    if raw is None or str(raw).strip() == "":
        return int(default)
    return int(raw)


def reset_pools():
    """Tras fork de gunicorn: el hijo no reutiliza sockets del padre."""
    global _pg_pools, _pg_pools_pid, _redis_pools
    pid = os.getpid()
    if _pg_pools_pid == pid and _pg_pools:
        for pool in list(_pg_pools.values()):
            try:
                pool.closeall()
            except Exception:
                logger.exception("Error al cerrar pool Postgres")
    _pg_pools = {}
    _pg_pools_pid = pid
    _redis_pools = {}


def _ensure_pg_pid():
    global _pg_pools, _pg_pools_pid
    pid = os.getpid()
    if _pg_pools_pid != pid:
        _pg_pools = {}
        _pg_pools_pid = pid


def _connect_kwargs(connector):
    timeout = _env_int("DB_CONNECT_TIMEOUT", 5)
    kwargs = {
        # RealDictCursor es el cursor que entrega DbConnector. Va como default
        # de la conexión y no como argumento de cursor(): la instrumentación de
        # OpenTelemetry traza el cursor por defecto de la conexión, y un
        # cursor_factory explícito la salta (sin spans de Postgres).
        "cursor_factory": psycopg2.extras.RealDictCursor,
        "connect_timeout": timeout,
        "keepalives": 1,
        "keepalives_idle": 30,
        "keepalives_interval": 10,
        "keepalives_count": 3,
    }
    if connector.database_url:
        kwargs["dsn"] = connector.database_url
        return ("url", connector.database_url), kwargs
    port = connector.db_port
    try:
        port = int(port)
    except (TypeError, ValueError):
        port = 5432
    kwargs.update(
        host=connector.db_host,
        port=port,
        database=connector.db_database,
        user=connector.db_username,
        password=connector.db_password,
    )
    key = ("discrete", connector.db_host, str(port), connector.db_database, connector.db_username)
    return key, kwargs


def _get_pg_pool(connector):
    _ensure_pg_pid()
    key, kwargs = _connect_kwargs(connector)
    pool = _pg_pools.get(key)
    if pool is None:
        minconn = max(1, _env_int("DB_POOL_MIN", 1))
        maxconn = max(minconn, _env_int("DB_POOL_MAX", 8))
        logger.info("Creando pool Postgres min=%s max=%s", minconn, maxconn)
        pool = ThreadedConnectionPool(minconn, maxconn, **kwargs)
        _pg_pools[key] = pool
    return pool


def _redis_ssl():
    return os.getenv("REDIS_SSL", "").strip().lower() in {"1", "true", "yes"}


def get_redis_client(host, port, bd=1):
    """Un ConnectionPool por (host, port, db, usuario, tls) en el proceso.

    Valkey exige usuario y TLS. La forma es la de firma: el secreto trae
    username/password y el values prende REDIS_SSL (ra-backend-values.yaml L59, L95-100).
    """
    host = host or os.getenv("REDIS_HOST") or REDIS_HOST
    try:
        port = int(port if port is not None else os.getenv("REDIS_PORT") or REDIS_PORT)
    except (TypeError, ValueError):
        port = 6379
    try:
        bd = int(bd)
    except (TypeError, ValueError):
        bd = 1
    username = (os.getenv("REDIS_USERNAME") or "").strip() or None
    password = os.getenv("REDIS_PASSWORD") or None
    use_ssl = _redis_ssl()
    key = (str(host), port, bd, username or "", use_ssl)
    pool = _redis_pools.get(key)
    if pool is None:
        kwargs = {
            "host": host,
            "port": port,
            "db": bd,
            "username": username,
            "password": password,
            "decode_responses": True,
            "max_connections": _env_int("REDIS_POOL_MAX", 32),
            "socket_connect_timeout": _env_int("REDIS_CONNECT_TIMEOUT", 2),
            "socket_timeout": _env_int("REDIS_SOCKET_TIMEOUT", 2),
        }
        if use_ssl:
            from redis.connection import SSLConnection

            kwargs["connection_class"] = SSLConnection
        pool = redis.ConnectionPool(**kwargs)
        _redis_pools[key] = pool
    return redis.Redis(connection_pool=pool)


class DbConnector:
    def __init__(self, params=None, return_cursor=False, **_kwargs):
        """Misma firma que el conector local de los microservicios."""
        self._connection = None
        self._cursor = None
        self._from_pool = False
        self.return_cursor = bool(return_cursor)
        logger.info("Inicializando administrador de conexiones")
        self.database_url = os.getenv("DATABASE_URL")
        self.db_host = os.getenv("DB_HOST")
        self.db_database = os.getenv("DB_DATABASE")
        self.db_username = os.getenv("DB_USER")
        self.db_password = os.getenv("DB_PASS")
        self.db_target_session_attrs = os.getenv("TARGET_SESSION_ATTRS", "read-write")
        self.db_port = os.getenv("DB_PORT", 5432)
        if isinstance(params, dict):
            self.db_host = params.get("HOST", self.db_host)
            self.db_database = params.get("DATABASE", self.db_database)
            self.db_username = params.get("USERNAME", self.db_username)
            self.db_password = params.get("PASSWORD", self.db_password)
            self.db_port = params.get("PORT", self.db_port)
            if params.get("DATABASE_URL"):
                self.database_url = params.get("DATABASE_URL")

    def __enter__(self):
        try:
            if not self._connection:
                pool = _get_pg_pool(self)
                self._connection = pool.getconn()
                self._from_pool = True
                self._connection.autocommit = True
                self._cursor = self._connection.cursor()
        except PoolError:
            logger.exception("Pool Postgres agotado")
            raise
        except Exception:
            logger.exception("Error al crear la conexion de base de datos")
            raise
        else:
            logger.debug("Retornando conexión")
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

    def __iter__(self):
        # El cursor de psycopg2 sí se recorre; el wrapper del pool no.
        # Código legado hace `for row in con.execute(...)`.
        cursor = self._cursor
        if cursor is None:
            return iter(())
        return iter(cursor)

    def fetchall(self):
        return self._cursor.fetchall()

    def fetchone(self):
        return self._cursor.fetchone()

    def cursor(self):
        return self._cursor

    def commit(self):
        if self._connection is not None:
            self._connection.commit()

    def rollback(self):
        if self._connection is not None:
            self._connection.rollback()

    def _release(self, discard=False):
        conn = self._connection
        self._connection = None
        self._cursor = None
        if not conn:
            return
        if self._from_pool:
            try:
                _get_pg_pool(self).putconn(conn, close=bool(discard))
            except Exception:
                logger.exception("Error al devolver conexion al pool")
                try:
                    conn.close()
                except Exception:
                    pass
            else:
                logger.debug("Conexión devuelta al pool")
            self._from_pool = False
            return
        try:
            conn.close()
        except Exception:
            logger.exception("Error al cerrar la conexion de base de datos")
        else:
            logger.info("La conexión se ha cerrado correctamente")

    def __exit__(self, type, value, traceback):
        try:
            if self._cursor:
                try:
                    self._cursor.close()
                except Exception:
                    pass
                self._cursor = None
            discard = type is not None
            if self._connection is not None and not discard:
                try:
                    if not self._connection.autocommit:
                        self._connection.rollback()
                except Exception:
                    discard = True
            if self._connection is None:
                logger.warning("")
                return
            self._release(discard=discard)
        except Exception:
            logger.exception("Error al cerrar la conexion de base de datos")
            self._connection = None
            self._cursor = None
            self._from_pool = False


class Cache(object):
    def __init__(self, host, port, ttl=60, bd=1):
        self.r = get_redis_client(host, port, bd)
        self.ttl = int(ttl) if ttl is not None else 60

    def set(self, key, value):
        logger.warning(type(value))
        try:
            self.r.setex(key, self.ttl, value)
        except Exception:
            logger.exception(f"Entradas : {key} -> {value}")

    def get(self, key):
        try:
            if key is None:
                return None
            return self.r.get(key)
        except Exception:
            logger.exception(f"Problemas para recuperar el Id {key}")
            return None

    def remove(self, key):
        try:
            self.r.delete(key)
            return key
        except Exception:
            logging.exception(f"Error al remover clave {key}")
            return None

    def set_dict(self, key, data: dict):
        try:
            value = json.dumps(data, default=str)
            self.r.setex(key, self.ttl, value)
        except DataError:
            logger.exception(f"Error al perocesar clave: {key}")
        except Exception:
            logger.exception(f"Error al perocesar clave: {key}")

    def get_dict(self, key):
        try:
            value = self.r.get(key)
            if value is None:
                return None
            return json.loads(value)
        except DataError:
            logger.exception(f"Error al perocesar clave: {key}")
        except TypeError:
            logger.exception("Error de tipo")
        except Exception:
            logger.exception(f"Error al perocesar clave: {key}")
        return None

    def get_list(self, key):
        try:
            value = self.r.get(key)
            if value is not None:
                data = json.loads(value)
                return data["lista"]
            return None
        except (DataError, TypeError, Exception):
            logger.exception(f"Error al perocesar clave: {key}")
            return None

    def set_list(self, key, value):
        logger.warning(type(value))
        if type(value) is list:
            value = json.dumps({"lista": value}, default=str)
        else:
            logger.warning(f"Valor Key: {key}, es de tipo {type(value)}")
        try:
            self.r.setex(key, self.ttl, value)
        except DataError:
            logger.exception(f"Error al perocesar clave: {key}")
        except Exception:
            logger.exception(f"Error al perocesar clave: {key}")

    def get_or_set(self, key, func):
        value = self.get(key)
        if value is None:
            value = func()
            self.set(key, value)
        return value
