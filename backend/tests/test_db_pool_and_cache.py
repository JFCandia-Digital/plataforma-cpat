import json
import os
import sys
import types
import unittest
from unittest.mock import MagicMock, patch

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def _stub_db_deps():
    if "psycopg2" in sys.modules:
        return
    psycopg2 = types.ModuleType("psycopg2")
    extras = types.ModuleType("psycopg2.extras")
    extras.DictCursor = object
    extras.RealDictCursor = object
    pool_mod = types.ModuleType("psycopg2.pool")

    class PoolError(Exception):
        pass

    class ThreadedConnectionPool:
        def __init__(self, *args, **kwargs):
            pass

        def getconn(self):
            raise PoolError("stub")

        def putconn(self, *args, **kwargs):
            pass

        def closeall(self):
            pass

    pool_mod.ThreadedConnectionPool = ThreadedConnectionPool
    pool_mod.PoolError = PoolError
    psycopg2.extras = extras
    psycopg2.pool = pool_mod
    redis_mod = types.ModuleType("redis")

    class ConnectionPool:
        def __init__(self, *args, **kwargs):
            pass

    class Redis:
        def __init__(self, *args, **kwargs):
            pass

    class DataError(Exception):
        pass

    redis_mod.ConnectionPool = ConnectionPool
    redis_mod.Redis = Redis
    redis_exc = types.ModuleType("redis.exceptions")
    redis_exc.DataError = DataError
    redis_mod.exceptions = redis_exc
    sys.modules["psycopg2"] = psycopg2
    sys.modules["psycopg2.extras"] = extras
    sys.modules["psycopg2.pool"] = pool_mod
    sys.modules["redis"] = redis_mod
    sys.modules["redis.exceptions"] = redis_exc


_stub_db_deps()


class DbConnectorPoolTest(unittest.TestCase):
    def setUp(self):
        os.environ.setdefault("DB_HOST", "db.example")
        os.environ.setdefault("DB_PORT", "5432")
        os.environ.setdefault("DB_DATABASE", "cpat")
        os.environ.setdefault("DB_USER", "cpat")
        os.environ.setdefault("DB_PASS", "x")
        from backend.shared.db_connector import connector as mod

        mod.reset_pools()
        self.mod = mod

    def tearDown(self):
        self.mod.reset_pools()

    def _pool(self, autocommit=True):
        conn = MagicMock()
        conn.autocommit = autocommit
        cur = MagicMock()
        conn.cursor.return_value = cur
        pool = MagicMock()
        pool.getconn.return_value = conn
        return pool, conn, cur

    def test_enter_gets_and_exit_puts_back(self):
        pool, conn, cur = self._pool()
        with patch.object(self.mod, "_get_pg_pool", return_value=pool):
            with self.mod.DbConnector() as db:
                db.execute("select 1")
        pool.getconn.assert_called_once()
        pool.putconn.assert_called_once_with(conn, close=False)
        cur.close.assert_called()

    def test_cursor_uses_the_connection_default(self):
        # OpenTelemetry traza el cursor por defecto de la conexión; un
        # cursor_factory explícito lo salta y Postgres queda sin spans.
        pool, conn, _cur = self._pool()
        with patch.object(self.mod, "_get_pg_pool", return_value=pool):
            with self.mod.DbConnector():
                pass
        conn.cursor.assert_called_once_with()

    def test_pool_connections_default_to_real_dict_cursor(self):
        _key, kwargs = self.mod._connect_kwargs(self.mod.DbConnector())
        self.assertIs(kwargs["cursor_factory"], self.mod.psycopg2.extras.RealDictCursor)

    def test_execute_is_iterable_like_psycopg_cursor(self):
        db = self.mod.DbConnector()
        db._cursor = [{"id": 1}]
        self.assertEqual(list(db), [{"id": 1}])
        db._cursor = None
        self.assertEqual(list(db), [])
        pool, conn, cur = self._pool()
        with patch.object(self.mod, "_get_pg_pool", return_value=pool):
            with self.mod.DbConnector(return_cursor=True) as cursor:
                self.assertIs(cursor, cur)
        pool.putconn.assert_called_once_with(conn, close=False)

    def test_error_discards_connection(self):
        pool, conn, _cur = self._pool()
        with patch.object(self.mod, "_get_pg_pool", return_value=pool):
            with self.assertRaises(RuntimeError):
                with self.mod.DbConnector():
                    raise RuntimeError("boom")
        pool.putconn.assert_called_once_with(conn, close=True)

    def test_nested_with_takes_two_conns(self):
        pool = MagicMock()
        c1, c2 = MagicMock(), MagicMock()
        c1.autocommit = True
        c2.autocommit = True
        c1.cursor.return_value = MagicMock()
        c2.cursor.return_value = MagicMock()
        pool.getconn.side_effect = [c1, c2]
        with patch.object(self.mod, "_get_pg_pool", return_value=pool):
            with self.mod.DbConnector() as outer:
                with self.mod.DbConnector() as inner:
                    inner.execute("select 2")
                outer.execute("select 1")
        self.assertEqual(pool.getconn.call_count, 2)
        self.assertEqual(pool.putconn.call_count, 2)

    def test_port_uses_db_port_not_gunicorn_port(self):
        os.environ["PORT"] = "8000"
        os.environ["DB_PORT"] = "5432"
        db = self.mod.DbConnector()
        self.assertEqual(str(db.db_port), "5432")


class CacheRedisPoolTest(unittest.TestCase):
    def test_get_or_set_and_dict_roundtrip(self):
        fake = MagicMock()
        store = {}

        def setex(key, ttl, value):
            store[key] = value

        def get(key):
            return store.get(key)

        fake.setex.side_effect = setex
        fake.get.side_effect = get
        with patch("backend.shared.db_connector.connector.get_redis_client", return_value=fake):
            from backend.shared.db_connector.connector import Cache

            cache = Cache("redis", 6379, ttl=30, bd=10)
            self.assertIsNone(cache.get_dict("k"))
            cache.set_dict("k", {"a": 1})
            self.assertEqual(cache.get_dict("k"), {"a": 1})
            hits = {"n": 0}

            def loader():
                hits["n"] += 1
                return "loaded"

            cache.set("x", "loaded")
            self.assertEqual(cache.get_or_set("x", loader), "loaded")
            self.assertEqual(hits["n"], 0)


class ListCacheTest(unittest.TestCase):
    def test_table_get_hit_skips_loader(self):
        from backend.modules.administracion.utils import list_cache

        class Mem:
            def __init__(self):
                self.store = {}
                self.r = self

            def get_dict(self, key):
                raw = self.store.get(key)
                return json.loads(raw) if raw else None

            def set_dict(self, key, data):
                self.store[key] = json.dumps(data, default=str)

            def remove(self, key):
                self.store.pop(key, None)

            def scan_iter(self, pattern):
                prefix = pattern.rstrip("*")
                for key in list(self.store):
                    if key.startswith(prefix):
                        yield key

        mem = Mem()
        with patch.object(list_cache, "cache", mem):
            calls = {"n": 0}

            def loader():
                calls["n"] += 1
                return {"items": [1]}, 200

            headers = {"oae": "578", "perfil": "1"}
            extra = {"q": "a"}
            body, status = list_cache.table_get("procedimientos", headers, extra, loader)
            self.assertEqual(status, 200)
            body2, status2 = list_cache.table_get("procedimientos", headers, extra, loader)
            self.assertEqual(body2, {"items": [1]})
            self.assertEqual(status2, 200)
            self.assertEqual(calls["n"], 1)
            list_cache.bust_tables("procedimientos")
            list_cache.table_get("procedimientos", headers, extra, loader)
            self.assertEqual(calls["n"], 2)

    def test_does_not_cache_non_200(self):
        from backend.modules.administracion.utils import list_cache

        class Mem:
            def __init__(self):
                self.store = {}
                self.r = self

            def get_dict(self, key):
                return None

            def set_dict(self, key, data):
                self.store[key] = data

            def remove(self, key):
                pass

            def scan_iter(self, pattern):
                return iter(())

        mem = Mem()
        with patch.object(list_cache, "cache", mem):

            def loader():
                return [], 404

            list_cache.table_get("formulario_respuestas", {"oae": "1", "perfil": "1"}, {"pa_id": 9}, loader)
            self.assertEqual(mem.store, {})


if __name__ == "__main__":
    unittest.main()
