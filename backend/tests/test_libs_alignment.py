"""Las ex-libs viven en backend/shared como parte del proyecto. Lo extra tiene que estar justificado."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHARED = ROOT / "backend" / "shared"

# Paquetes compartidos (antes path-deps en backend/libs).
SHARED_PACKAGES = frozenset(
    {
        "archivo_transacciones",
        "auditoria_service",
        "check_permission",
        "claveunica",
        "constantes",
        "db_connector",
        "error_handler",
        "jwt_connector",
        "log_connector",
        "logger",
        "periodos",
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

BARE_IMPORT = re.compile(r"^\s*(from|import) (%s)\b" % "|".join(sorted(SHARED_PACKAGES)), re.M)


def _python_files():
    for base in ("backend", "tests", "docker", "scripts"):
        target = ROOT / base
        if not target.exists():
            continue
        for path in target.rglob("*.py"):
            if "__pycache__" not in path.parts and ".venv" not in path.parts:
                yield path


class LibsAlignmentTest(unittest.TestCase):
    def test_shared_packages(self):
        present = {p.name for p in SHARED.iterdir() if p.is_dir() and p.name != "__pycache__"}
        self.assertEqual(present, SHARED_PACKAGES)
        for name in SHARED_PACKAGES:
            self.assertTrue((SHARED / name / "__init__.py").is_file(), name)

    def test_libs_folder_is_gone(self):
        self.assertFalse((ROOT / "backend" / "libs").exists())
        for name in REMOVED_WITH_DEVEL:
            self.assertFalse((SHARED / name).exists(), name)

    def test_shared_is_not_installed_by_poetry(self):
        text = (ROOT / "backend" / "pyproject.toml").read_text(encoding="utf-8")
        self.assertNotIn("backend/libs", text)
        self.assertNotIn("backend/shared", text.split("#")[0])
        self.assertNotIn("develop = true", text)
        self.assertNotIn("smorest-crud =", text)
        dockerfile = (ROOT / "backend" / "Dockerfile").read_text(encoding="utf-8")
        self.assertNotIn("backend/libs", dockerfile)

    def test_imports_use_backend_shared(self):
        hits = []
        for path in _python_files():
            body = path.read_text(encoding="utf-8", errors="replace")
            for match in BARE_IMPORT.finditer(body):
                line = body.count("\n", 0, match.start()) + 1
                hits.append(f"{path.relative_to(ROOT)}:{line}")
        self.assertEqual(hits, [])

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
            # AGREGAR ESTA LÍNEA:
            if ".venv" in path.parts or "tests" in path.parts:
                continue
            body = path.read_text(encoding="utf-8", errors="replace")
            for token in banned:
                if token in body:
                    hits.append(f"{path.relative_to(ROOT)}:{token}")
        self.assertEqual(hits, [])

    def test_no_per_module_log_config_yaml(self):
        leftover = [path for path in (ROOT / "backend").rglob("log_config.yaml") if "shared" not in path.parts]
        self.assertEqual(leftover, [])

    def test_db_connector_pool_is_documented_cert_delta(self):
        connector = (SHARED / "db_connector" / "connector.py").read_text(encoding="utf-8")
        self.assertIn("ThreadedConnectionPool", connector)
        self.assertIn("class Cache", connector)


if __name__ == "__main__":
    unittest.main()
