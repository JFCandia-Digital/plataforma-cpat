"""Las libs de cert son las de devel. Lo extra tiene que estar justificado."""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIBS = ROOT / "libs"

# Misma lista que cpat-ms-backend-api-devel/libs (carpeta, no poetry path).
DEVEL_LIB_DIRS = frozenset(
    {
        "auditoria-service",
        "check_permission",
        "claveunica",
        "constantes",
        "db-connector",
        "jwt-connector",
        "log-connector",
        "logger",
    }
)

# Devel las sacó. backend/ no las importaba.
REMOVED_WITH_DEVEL = frozenset(
    {
        "smorest-crud",
        "flask-acl",
        "base-models",
        "roles_and_permissions",
        "sqlalchemy-softdelete",
    }
)


class LibsAlignmentTest(unittest.TestCase):
    def test_lib_dirs_match_devel(self):
        present = {p.name for p in LIBS.iterdir() if p.is_dir()}
        self.assertEqual(present, DEVEL_LIB_DIRS)

    def test_removed_dirs_are_gone(self):
        for name in REMOVED_WITH_DEVEL:
            self.assertFalse((LIBS / name).exists(), name)

    def test_pyproject_dropped_smorest_crud(self):
        text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        self.assertNotIn('path = "libs/smorest-crud"', text)
        self.assertNotIn("smorest-crud =", text)
        self.assertIn("log-connector", text)
        self.assertIn("auditoria-service", text)

    def test_backend_does_not_import_removed_libs(self):
        banned = (
            "smorest_crud",
            "flask_acl",
            "base_models",
            "roles_and_permissions",
            "sqlalchemy_softdelete",
        )
        hits = []
        for path in (ROOT / "backend").rglob("*.py"):
            body = path.read_text(encoding="utf-8", errors="replace")
            for token in banned:
                if token in body:
                    hits.append(f"{path.relative_to(ROOT)}:{token}")
        self.assertEqual(hits, [])

    def test_no_per_module_log_config_yaml(self):
        leftover = list((ROOT / "backend").rglob("log_config.yaml"))
        self.assertEqual(leftover, [])

    def test_db_connector_pool_is_documented_cert_delta(self):
        connector = (
            ROOT / "libs" / "db-connector" / "db_connector" / "connector.py"
        ).read_text(encoding="utf-8")
        docs = (ROOT / "docs" / "devel-es-la-ley.md").read_text(encoding="utf-8")
        self.assertIn("ThreadedConnectionPool", connector)
        self.assertIn("class Cache", connector)
        self.assertIn("devel-es-la-ley.md", connector)
        self.assertIn("ThreadedConnectionPool", docs)
        self.assertIn("log_config.yaml", docs)


if __name__ == "__main__":
    unittest.main()
