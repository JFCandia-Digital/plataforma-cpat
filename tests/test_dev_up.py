"""scripts/dev_up.py — parseo, aliases devel y defensas (sin Docker ni RDS)."""

from __future__ import annotations

import importlib.util
import os
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_dev_up():
    path = ROOT / "scripts" / "dev_up.py"
    spec = importlib.util.spec_from_file_location("cpat_dev_up", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


du = load_dev_up()


class ParseDotenvTest(unittest.TestCase):
    def test_quotes_export_and_crlf(self):
        text = 'export JWT_SECRET_KEY="abc"\r\nDB_PASS=xyz\r\n# comment\r\nEMPTY=\r\n'
        data = du.parse_dotenv(text)
        self.assertEqual(data["JWT_SECRET_KEY"], "abc")
        self.assertEqual(data["DB_PASS"], "xyz")
        self.assertEqual(data["EMPTY"], "")

    def test_aliases_fill_autenticacion_names(self):
        merged, notes = du.apply_aliases(
            {
                "CU_CLIENT_ID": "id-1",
                "CU_CLIENT_SECRET": "s",
                "REDIRECT_URL": "http://127.0.0.1:8000/callback/claveunica",
                "DB_PASSWORD": "p",
            }
        )
        self.assertEqual(merged["CLAVE_UNICA_CLIENT_ID"], "id-1")
        self.assertEqual(merged["CLAVE_UNICA_CLIENT_SECRET"], "s")
        self.assertEqual(merged["CLAVE_UNICA_REDIRECT_URI"], "http://127.0.0.1:8000/callback/claveunica")
        self.assertEqual(merged["DB_PASS"], "p")
        self.assertTrue(any("CU_CLIENT_ID" in n for n in notes))

    def test_aliases_do_not_clobber_canonical(self):
        merged, _ = du.apply_aliases(
            {"CU_CLIENT_ID": "old", "CLAVE_UNICA_CLIENT_ID": "canon"}
        )
        self.assertEqual(merged["CLAVE_UNICA_CLIENT_ID"], "canon")


class GuardrailsTest(unittest.TestCase):
    def test_kubectl_describe_is_detected(self):
        dump = "Name: cpat-api\nNamespace: cpat\n----\nData\n====\nDB_HOST: 1\n"
        self.assertTrue(du.looks_like_kubectl_describe(dump))
        self.assertFalse(du.looks_like_kubectl_describe("JWT_SECRET_KEY=x\nDB_HOST=y\n"))

    def test_devel_rds_rejected(self):
        self.assertTrue(du.looks_like_devel_rds("cpat-devel.cluster-abc.rds.amazonaws.com"))
        self.assertTrue(du.looks_like_devel_rds("something.aurora.amazonaws.com"))
        self.assertFalse(du.looks_like_devel_rds("rds-cpat-cert.cvkeeokq0jg3.us-west-2.rds.amazonaws.com"))

    def test_cert_bucket_ok_devel_bucket_flagged(self):
        self.assertFalse(du.looks_like_non_cert_bucket("bucket-cpat-cert"))
        self.assertTrue(du.looks_like_non_cert_bucket("contenidos.cpat.devel.dgd.cl"))

    def test_cluster_redis_remapped(self):
        out = {"REDIS_HOST": "redis", "REDIS_URL": "redis://redis:6379/0"}
        self.assertTrue(du.remap_cluster_redis(out))
        self.assertEqual(out["REDIS_HOST"], "127.0.0.1")
        self.assertEqual(out["REDIS_PORT"], "6380")
        self.assertEqual(out["REDIS_URL"], "redis://127.0.0.1:6380/0")

    def test_redis_url_without_host_key(self):
        out = {"REDIS_URL": "redis://cpat-redis:6379/0"}
        self.assertTrue(du.remap_cluster_redis(out))
        self.assertEqual(out["REDIS_URL"], "redis://127.0.0.1:6380/0")

    def test_local_redis_untouched(self):
        out = {"REDIS_HOST": "127.0.0.1", "REDIS_URL": "redis://127.0.0.1:6380/0"}
        self.assertFalse(du.remap_cluster_redis(out))


class IngestPasteTest(unittest.TestCase):
    def test_kubectl_file_dies(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cm.txt"
            path.write_text(
                "Name: foo\nNamespace: cpat\n----\nData\n====\nDB_HOST:\n----\n",
                encoding="utf-8",
            )
            with self.assertRaises(SystemExit):
                du.ingest_paste(path)

    def test_devel_db_host_is_a_warning_not_a_stop(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "env"
            path.write_text(
                "JWT_SECRET_KEY=x\nDB_HOST=foo.aurora.amazonaws.com\nDB_PASS=p\nDB_USER=u\nDB_DATABASE=cpat\n",
                encoding="utf-8",
            )
            values = du.ingest_paste(path)
        self.assertEqual(values["DB_HOST"], "foo.aurora.amazonaws.com")

    def test_utf16_and_laptop_tweaks(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "env.txt"
            body = (
                "JWT_SECRET_KEY=secret\n"
                "DB_HOST=rds-cpat-cert.cvkeeokq0jg3.us-west-2.rds.amazonaws.com\n"
                "DB_USER=app_cpat_cert\n"
                "DB_PASS=hidden\n"
                "DB_DATABASE=cpat\n"
                "ENVIRONMENT=cert\n"
                "FORCE_HTTPS=true\n"
                "BASE_URL=http://localhost:3000\n"
                "REDIS_HOST=redis\n"
                "CU_CLIENT_ID=cid\n"
            )
            path.write_bytes(body.encode("utf-16"))
            values = du.ingest_paste(path)
        self.assertEqual(values["ENVIRONMENT"], "local")
        self.assertEqual(values["FORCE_HTTPS"], "false")
        self.assertTrue(values["BASE_URL"].endswith("/"))
        self.assertEqual(values["REDIS_URL"], "redis://127.0.0.1:6380/0")
        self.assertEqual(values["CLAVE_UNICA_CLIENT_ID"], "cid")
        self.assertEqual(du.missing_required(values), [])

    def test_write_env_uses_example_order_without_alias_dupes(self):
        orig_dest, orig_example = du.DEST_ENV, du.EXAMPLE
        with tempfile.TemporaryDirectory() as tmp:
            example = Path(tmp) / ".env.example"
            dest = Path(tmp) / ".env"
            example.write_text("JWT_SECRET_KEY=\nDB_HOST=\n# fin\n", encoding="utf-8")
            du.EXAMPLE = example
            du.DEST_ENV = dest
            try:
                du.write_env(
                    {
                        "JWT_SECRET_KEY": "s",
                        "DB_HOST": "h",
                        "CU_CLIENT_ID": "should-not-appear",
                        "EXTRA_TEAM": "ok",
                    }
                )
            finally:
                du.DEST_ENV = orig_dest
                du.EXAMPLE = orig_example
            text = dest.read_text(encoding="utf-8")
        self.assertIn("JWT_SECRET_KEY=s", text)
        self.assertIn("DB_HOST=h", text)
        self.assertIn("EXTRA_TEAM=ok", text)
        self.assertNotIn("CU_CLIENT_ID=", text)
        self.assertIn("No commitear", text)

    def test_fill_s3_keeps_pasted_keys_and_drops_profile(self):
        values = {
            "AWS_ACCESS_KEY_ID": "AKIAEXAMPLE",
            "AWS_SECRET_ACCESS_KEY": "secret",
            "AWS_PROFILE": "no-va-al-env",
        }
        called = []

        def exporter(profile):
            called.append(profile)
            return {}

        origin = du.fill_generated_s3(values, exporter=exporter)
        self.assertEqual(origin, "pegadas")
        self.assertEqual(called, [])
        self.assertNotIn("AWS_PROFILE", values)
        self.assertEqual(values["AWS_ACCESS_KEY_ID"], "AKIAEXAMPLE")

    def test_fill_s3_uses_profile_only_when_keys_are_empty(self):
        old = os.environ.get("AWS_PROFILE")
        os.environ["AWS_PROFILE"] = "demo"
        try:
            values = {"AWS_ACCESS_KEY_ID": "", "AWS_SECRET_ACCESS_KEY": "   "}
            origin = du.fill_generated_s3(
                values,
                exporter=lambda profile: {
                    "AWS_ACCESS_KEY_ID": "TEMP",
                    "AWS_SECRET_ACCESS_KEY": "TEMPSEC",
                    "AWS_SESSION_TOKEN": "TOK",
                }
                if profile == "demo"
                else None,
            )
        finally:
            if old is None:
                os.environ.pop("AWS_PROFILE", None)
            else:
                os.environ["AWS_PROFILE"] = old
        self.assertEqual(origin, "generadas")
        self.assertEqual(values["AWS_ACCESS_KEY_ID"], "TEMP")
        self.assertEqual(values["AWS_SESSION_TOKEN"], "TOK")
        self.assertEqual(values["AWS_REGION"], "us-west-2")

    def test_write_env_header_says_where_s3_came_from(self):
        orig_dest, orig_example = du.DEST_ENV, du.EXAMPLE
        with tempfile.TemporaryDirectory() as tmp:
            example = Path(tmp) / ".env.example"
            dest = Path(tmp) / ".env"
            example.write_text("AWS_ACCESS_KEY_ID=\n", encoding="utf-8")
            du.EXAMPLE = example
            du.DEST_ENV = dest
            try:
                du.write_env({"AWS_ACCESS_KEY_ID": "AKIAEXAMPLE"}, s3_origin="pegadas")
            finally:
                du.DEST_ENV = orig_dest
                du.EXAMPLE = orig_example
            text = dest.read_text(encoding="utf-8")
        self.assertIn("vienen del archivo que pegaste", text)
        self.assertIn("CPAT_POSTGRES", text)
        self.assertNotIn("AWS_PROFILE=", text)


class LayoutTest(unittest.TestCase):
    def test_wrappers_and_gitignore(self):
        self.assertTrue((ROOT / "scripts" / "dev_up.py").is_file())
        self.assertTrue((ROOT / "scripts" / "dev-up.cmd").is_file())
        self.assertTrue((ROOT / "scripts" / "dev-up.sh").is_file())
        self.assertTrue((ROOT / "scripts" / "dev-up.ps1").is_file())
        self.assertTrue((ROOT / "scripts" / "env.local.example").is_file())
        gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("scripts/env.local", gitignore)
        example = (ROOT / "scripts" / "env.local.example").read_text(encoding="utf-8")
        self.assertIn("JWT_SECRET_KEY=", example)
        self.assertIn("--postgres local", example)

    def test_docs_exist(self):
        gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("docs/devel-es-la-ley.md", gitignore)
        compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
        self.assertIn("redis:7-alpine", compose)
        self.assertIn("env_file:", compose)
        self.assertIn("REDIS_HOST: cpat-redis", compose)
        self.assertIn("5433:5432", compose)
        self.assertIn("postgres-init", compose)
        self.assertNotIn("8010:8000", compose)
        self.assertIn("8000:8000", compose)
        self.assertNotIn("8001:8000", compose)
        self.assertFalse((ROOT / "docs" / "bienvenida.md").is_file())
        self.assertFalse((ROOT / "docs" / "local-env.md").is_file())
        self.assertFalse((ROOT / "scripts" / "README.md").is_file())
        guide = (ROOT / "docs" / "guia-del-desarrollador.md").read_text(encoding="utf-8")
        self.assertIn("python3 scripts/dev_up.py --stack host-env-db", guide)
        self.assertIn("py -3 scripts\\dev_up.py --stack host-env-db", guide)
        self.assertIn("Linux", guide)
        self.assertIn("macOS", guide)
        self.assertIn("Windows", guide)
        self.assertIn("Apple Silicon", guide)
        self.assertNotIn("SSO", compose)
        self.assertNotIn(".aws", compose)
        self.assertIn("AWS_ACCESS_KEY_ID", compose)
        self.assertIn("backend/app.py", guide)
        self.assertIn("backend/modules/", guide)
        self.assertIn("backend/shared/", guide)
        self.assertIn("GET /oauth", guide)
        self.assertIn("cpat-front", guide)
        self.assertIn("frontend/", guide)
        front_wf = (ROOT / ".github" / "workflows" / "cpat-front-cert.yaml").read_text(encoding="utf-8")
        self.assertIn("frontend/**", front_wf)
        self.assertIn("docker/frontend/Dockerfile", front_wf)
        self.assertNotIn("environment:", front_wf)
        self.assertNotIn("vars.", front_wf)
        self.assertIn("LOGOUT_URI: https://cpat.cert.digital.gob.cl/auth/logout", front_wf)
        self.assertIn("LOGOUT_WEB: \"${{ env.SITE_URL }}\"", front_wf)
        entry = (ROOT / "docker" / "backend" / "docker-entrypoint.sh").read_text(encoding="utf-8")
        self.assertIn("opentelemetry-instrument", entry)
        self.assertIn('[ "$1" = "gunicorn" ]', entry)
        gconf = (ROOT / "docker" / "backend" / "gunicorn_conf.py").read_text(encoding="utf-8")
        self.assertIn("def post_fork", gconf)
        self.assertIn("auto_instrumentation import initialize", gconf)
        self.assertIn("OTEL_SDK_DISABLED", gconf)
        api_values = (ROOT / "backend" / "helm" / "values-cpat-api-cert.yaml").read_text(encoding="utf-8")
        self.assertIn("OTEL_PYTHON_EXCLUDED_URLS", api_values)
        self.assertIn("OTEL_EXPORTER_OTLP_ENDPOINT", api_values)
        self.assertIn('ENV: "#{ENV}#"', api_values)
        self.assertIn('URL_GESTOR_CODIGO: "#{URL_GESTOR_CODIGO}#"', api_values)
        api_wf = (ROOT / ".github" / "workflows" / "cpat-api-cert.yaml").read_text(encoding="utf-8")
        self.assertIn('ENV: "${{ vars.ENV }}"', api_wf)
        self.assertIn("devel|cert|prod", api_wf)
        self.assertIn('URL_GESTOR_CODIGO: "${{ vars.URL_GESTOR_CODIGO }}"', api_wf)
        self.assertIn("rollout status deploy/cpat-api", api_wf)
        self.assertIn("in-cluster contract attempt", api_wf)
        self.assertTrue((ROOT / "frontend" / "plugins" / "otel.client.js").is_file())
        self.assertNotIn("bienvenida.md", guide)
        self.assertNotIn("local-env.md", guide)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("docs/guia-del-desarrollador.md", readme)
        override = (ROOT / "docker-compose.postgres.yml").read_text(encoding="utf-8")
        self.assertIn("DB_HOST: cpat-postgres", override)
        init_sql = (ROOT / "docker" / "backend" / "postgres-init" / "01-schema.sql").read_text(
            encoding="utf-8"
        )
        self.assertIn("CREATE SCHEMA IF NOT EXISTS cpat", init_sql)
        gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("**/.env", gitignore)
        self.assertIn("scripts/env.local", gitignore)
        src = (ROOT / "scripts" / "dev_up.py").read_text(encoding="utf-8")
        self.assertIn("from waitress import serve", src)
        pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn("win32", pyproject)
        self.assertIn("waitress", pyproject)


class PostgresChoiceTest(unittest.TestCase):
    def test_apply_compose_postgres_fills_local_db(self):
        out = du.apply_compose_postgres({"JWT_SECRET_KEY": "s", "DB_HOST": "old"})
        self.assertEqual(out["DB_HOST"], "127.0.0.1")
        self.assertEqual(out["DB_PORT"], "5433")
        self.assertEqual(out["DB_USER"], "cpat")
        self.assertEqual(out["DB_PASS"], "cpat_local")
        self.assertEqual(out["DB_DATABASE"], "cpat")
        self.assertEqual(out["CPAT_POSTGRES"], "local")
        self.assertEqual(out["JWT_SECRET_KEY"], "s")

    def test_apply_compose_postgres_placeholder_jwt(self):
        out = du.apply_compose_postgres({})
        self.assertEqual(out["JWT_SECRET_KEY"], du.LOCAL_JWT_PLACEHOLDER)

    def test_resolve_explicit_and_env(self):
        self.assertEqual(
            du.resolve_postgres_mode("local", {}, interactive=False),
            "local",
        )
        self.assertEqual(
            du.resolve_postgres_mode("env", {"DB_HOST": "h"}, interactive=False),
            "env",
        )
        self.assertEqual(
            du.resolve_postgres_mode(None, {"CPAT_POSTGRES": "local"}, interactive=False),
            "local",
        )
        self.assertEqual(
            du.resolve_postgres_mode(
                None,
                {"CPAT_POSTGRES": "local", "DB_HOST": "127.0.0.1", "DB_PORT": "5432"},
                interactive=False,
            ),
            "env",
        )
        self.assertEqual(
            du.resolve_stack(
                None,
                None,
                {"CPAT_STACK": "host-local-db", "DB_HOST": "127.0.0.1", "DB_PORT": "5432"},
                interactive=False,
            ),
            ("host-env-db", "env"),
        )
        self.assertEqual(
            du.resolve_postgres_mode(None, {"DB_HOST": "10.0.0.5"}, interactive=False),
            "env",
        )
        with self.assertRaises(SystemExit):
            du.resolve_postgres_mode(None, {}, interactive=False)

    def test_parser_accepts_postgres_flag(self):
        args = du.build_parser().parse_args(["--postgres", "local", "--check"])
        self.assertEqual(args.postgres, "local")

    def test_resolve_stack_from_flags(self):
        self.assertEqual(
            du.resolve_stack("docker", None, {}, interactive=False),
            ("docker", "local"),
        )
        self.assertEqual(
            du.resolve_stack(None, "env", {}, interactive=False),
            ("host-env-db", "env"),
        )
        self.assertEqual(
            du.resolve_stack(None, None, {"CPAT_STACK": "prepare"}, interactive=False),
            ("prepare", None),
        )

    def test_compose_up_args_docker_and_workers(self):
        args = du.compose_up_args("docker", workers=True, root=ROOT)
        joined = " ".join(args)
        self.assertIn("docker-compose.yml", joined)
        self.assertIn("docker-compose.postgres.yml", joined)
        self.assertIn("local-postgres", joined)
        self.assertIn("workers", joined)
        host_db = du.compose_up_args("docker-env-db", workers=False, root=ROOT)
        self.assertNotIn("postgres.yml", " ".join(host_db))

    def test_parser_accepts_stack_and_workers(self):
        args = du.build_parser().parse_args(["--stack", "docker", "--workers"])
        self.assertEqual(args.stack, "docker")
        self.assertTrue(args.workers)

    def test_compose_file_args_use_forward_slashes(self):
        args = du.compose_up_args("docker", workers=False, root=Path("/tmp/cpat-os"))
        joined = " ".join(args)
        self.assertIn("/tmp/cpat-os/docker-compose.yml", joined)
        self.assertIn("/tmp/cpat-os/docker-compose.postgres.yml", joined)
        self.assertNotIn("\\", joined)


class PlatformHelpersTest(unittest.TestCase):
    def test_interpreter_313_windows_and_unix(self):
        self.assertEqual(
            du.interpreter_313_command(
                "Windows", lambda name: "C:/py.exe" if name == "py" else None
            ),
            ["C:/py.exe", "-3.13"],
        )
        self.assertEqual(
            du.interpreter_313_command(
                "Darwin",
                lambda name: "/opt/homebrew/bin/python3.13" if name == "python3.13" else None,
            ),
            ["/opt/homebrew/bin/python3.13"],
        )
        self.assertIsNone(du.interpreter_313_command("Linux", lambda _name: None))

    def test_python313_hint_by_chip(self):
        self.assertIn("/opt/homebrew", du.python313_hint("Darwin", "arm64"))
        self.assertIn("/usr/local", du.python313_hint("Darwin", "x86_64"))
        self.assertIn("python3.13", du.python313_hint("Linux", "x86_64"))
        self.assertIn("py -3.13", du.python313_hint("Windows", "AMD64"))

    def test_brew_lib_dir(self):
        self.assertEqual(du.brew_lib_dir("/opt/homebrew"), "/opt/homebrew/lib")
        self.assertEqual(du.brew_lib_dir("/usr/local"), "/usr/local/lib")
        self.assertIsNone(du.brew_lib_dir(None))
        self.assertIsNone(du.brew_lib_dir("  "))

    def test_linux_docker_socket_message(self):
        msg = du.compose_failure_message(
            "permission denied while trying to connect to the Docker daemon socket",
            system="Linux",
        )
        self.assertIn("grupo docker", msg)
        other = du.compose_failure_message(
            "Cannot connect to the Docker daemon", system="Darwin"
        )
        self.assertIn("corriendo", other)

    def test_db_upgrade_uses_repo_database(self):
        import importlib.util

        path = ROOT / "scripts" / "db_upgrade.py"
        spec = importlib.util.spec_from_file_location("cpat_db_upgrade", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertEqual(mod.database_dir(), ROOT / "backend" / "modules" / "migracion" / "migrations")
        self.assertTrue((ROOT / "backend" / "modules" / "migracion" / "migrations" / "alembic.ini").is_file())
        self.assertTrue((ROOT / "backend" / "modules" / "migracion" / "migrations" / "env.py").is_file())
        wf = (ROOT / ".github" / "workflows" / "cpat-api-cert.yaml").read_text(encoding="utf-8")
        self.assertNotIn("digital-gob-cl/cpat-database", wf)
        self.assertIn("app_code/backend/modules/migracion/migrations", wf)
        self.assertIn("python:3.13", wf)
        self.assertIn("python apply.py", wf)
        self.assertIn("docker/backend/Dockerfile", wf)
        dev_up_text = (ROOT / "scripts" / "dev_up.py").read_text(encoding="utf-8")
        self.assertIn('ROOT / "docker" / "backend" / "gunicorn_conf.py"', dev_up_text)
        self.assertNotIn('ROOT / "docker" / "gunicorn_conf.py"', dev_up_text)
        self.assertTrue((ROOT / "docker" / "backend" / "gunicorn_conf.py").is_file())
        self.assertIn("backend/helm/values.yaml", wf)
        self.assertIn("./app_code/helm/values.yaml", wf)
        self.assertNotIn("python3 -m venv", wf)
        apply = (ROOT / "backend" / "modules" / "migracion" / "migrations" / "apply.py").read_text(encoding="utf-8")
        self.assertIn("f8fcdc9d6523", apply)
        self.assertIn("2316865e1329", apply)
        guide = (ROOT / "docs" / "guia-del-desarrollador.md").read_text(encoding="utf-8")
        self.assertIn("backend/modules/migracion/migrations", guide)
        self.assertIn("f8fcdc9d6523", guide)
        self.assertIn("scripts/db_migration_check.py", guide)
        self.assertNotIn("clonado al lado", guide)
        check = (ROOT / "scripts" / "db_migration_check.py").read_text(encoding="utf-8")
        self.assertIn("cpat-mig-check", check)
        self.assertIn("downgrade", check)
        self.assertIn("No lee el .env", check)
        self.assertNotIn("load_dotenv", check)

    def test_unused_env_lists_old_names_not_db_host(self):
        names = du.unused_env_keys(
            {"DB_HOST": "h", "DB_PASSWORD": "p", "NOT_A_REAL_CPAT_VAR": "x"}
        )
        self.assertIn("NOT_A_REAL_CPAT_VAR", names)
        self.assertIn("DB_PASSWORD", names)
        self.assertNotIn("DB_HOST", names)

    def test_poetry_cmd_on_windows(self):
        cmd = du.poetry_install_command(
            r"C:\Users\dev\AppData\Roaming\Python\Scripts\poetry.cmd",
            windows=True,
        )
        joined = " ".join(cmd or [])
        self.assertIn("/c", joined)
        self.assertIn("poetry.cmd", joined)
        self.assertIn("install", joined)
        direct = du.poetry_install_command("/usr/local/bin/poetry", windows=False)
        self.assertEqual(direct, ["/usr/local/bin/poetry", "install"])


if __name__ == "__main__":
    unittest.main()
