import os
import sys
import unittest
from unittest.mock import patch

MIGRATIONS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "modules", "migracion", "migrations"))
if MIGRATIONS not in sys.path:
    sys.path.insert(0, MIGRATIONS)

import apply as apply_mod  # noqa: E402


class _Cursor:
    def __init__(self, version, tiene_url_path, tiene_tabla=True):
        self.version = version
        self.tiene_url_path = tiene_url_path
        self.tiene_tabla = tiene_tabla
        self.updates = []
        self._sql = ""

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, sql, params=None):
        self._sql = sql
        if params:
            self.updates.append(params)

    def fetchall(self):
        return [(self.version,)]

    def fetchone(self):
        sql = self._sql.lower()
        if "information_schema.tables" in sql and "alembic_version" in sql:
            return (1,) if self.tiene_tabla else None
        if self.tiene_url_path:
            return (1,)
        return None


class _Conn:
    def __init__(self, version, tiene_url_path, tiene_tabla=True):
        self.cursor_obj = _Cursor(version, tiene_url_path, tiene_tabla)

    def cursor(self):
        return self.cursor_obj


class RebobinarDumpProduccionTest(unittest.TestCase):
    def test_dump_sin_url_path_vuelve_a_la_revision_166(self):
        conn = _Conn("9611c2f091be", tiene_url_path=False)
        with patch.dict(os.environ, {"DB_HOST": "cpat-production-cpat.proxy.example"}):
            apply_mod._rebobinar_dump_si_falta_el_esquema(conn)
        self.assertEqual(conn.cursor_obj.updates, [("30d97ecce7f6", "9611c2f091be")])

    def test_esquema_al_dia_no_se_toca(self):
        conn = _Conn("9611c2f091be", tiene_url_path=True)
        with patch.dict(os.environ, {"DB_HOST": "cpat-production-cpat.proxy.example"}):
            apply_mod._rebobinar_dump_si_falta_el_esquema(conn)
        self.assertEqual(conn.cursor_obj.updates, [])

    def test_otra_marca_no_se_toca(self):
        conn = _Conn("e7c1a9b04d22", tiene_url_path=False)
        with patch.dict(os.environ, {"DB_HOST": "cpat-production-cpat.proxy.example"}):
            apply_mod._rebobinar_dump_si_falta_el_esquema(conn)
        self.assertEqual(conn.cursor_obj.updates, [])

    def test_la_base_antigua_no_se_rebobina(self):
        conn = _Conn("9611c2f091be", tiene_url_path=False)
        with patch.dict(os.environ, {"DB_HOST": "rds-cpat-prod.example.rds.amazonaws.com"}):
            apply_mod._rebobinar_dump_si_falta_el_esquema(conn)
        self.assertEqual(conn.cursor_obj.updates, [])

    def test_base_vacia_sin_alembic_version_no_rebobina(self):
        conn = _Conn("9611c2f091be", tiene_url_path=False, tiene_tabla=False)
        with patch.dict(os.environ, {"DB_HOST": "cpat-postgres"}):
            apply_mod._rebobinar_dump_si_falta_el_esquema(conn)
        self.assertEqual(conn.cursor_obj.updates, [])
