import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class AuthModuleAlignmentTest(unittest.TestCase):
    def test_package_is_backend_not_cpat_api(self):
        self.assertTrue((ROOT / "backend").is_dir())
        self.assertFalse((ROOT / "cpat_api").exists())
        self.assertTrue((ROOT / "backend" / "wsgi.py").is_file())

    def test_homemade_auth_module_is_gone(self):
        self.assertFalse((ROOT / "backend" / "auth.py").exists())
        self.assertTrue((ROOT / "backend" / "auth_local.py").is_file())
        self.assertTrue((ROOT / "backend" / "shared" / "error_handler" / "http_errors.py").is_file())

    def test_materialize_cert_env_is_gone(self):
        self.assertFalse((ROOT / "scripts" / "materialize-cert-env.py").exists())

    def test_autenticacion_matches_devel_contract(self):
        text = (ROOT / "backend" / "modules" / "autenticacion" / "routes" / "autenticacion.py").read_text()
        self.assertIn('Blueprint("autenticacion"', text)
        self.assertIn('@blp.route("/oauth")', text)
        self.assertIn('@blp.route("/callback/claveunica")', text)
        self.assertIn('@blp.route("/refresh"', text)
        self.assertIn("auth/callback?token={access_token}&rut={rut}", text)
        self.assertNotIn("/auth/login", text)

    def test_factory_uses_devel_swagger_and_autenticacion_prefix(self):
        text = (ROOT / "backend" / "app.py").read_text()
        self.assertIn("from backend.swagger_policy import", text)
        self.assertIn("openapi_app_config()", text)
        self.assertIn("talisman_csp()", text)
        self.assertIn("install_swagger_aliases(app)", text)
        self.assertNotIn("content_security_policy=False", text)
        self.assertIn("timedelta(hours=4)", text)
        self.assertIn("autenticacion_blp", text)
        self.assertIn("auth_local_bp", text)
        self.assertNotIn("from backend.auth import", text)
        policy = (ROOT / "backend" / "swagger_policy.py").read_text()
        self.assertIn('OPENAPI_URL_PREFIX = "/"', policy)
        self.assertIn('OPENAPI_SWAGGER_UI_PATH = "/docs"', policy)

    def test_helm_publishes_oauth_callback_not_auth_login(self):
        text = (ROOT / "helm" / "values-cpat-api-cert.yaml").read_text()
        self.assertIn("/oauth", text)
        self.assertIn("/callback/claveunica", text)
        self.assertIn("/refresh", text)
        self.assertIn("/docs", text)
        self.assertIn("/docs-spec", text)
        self.assertIn("/openapi.json", text)
        self.assertNotIn("/auth/login", text)
        self.assertNotIn("/auth/verify", text)
        self.assertIn("BASE_URL: https://cpat.cert.digital.gob.cl/", text)

    def test_smoke_catalog_dropped_parallel_auth(self):
        from backend.smoke_catalog import probe_by_id

        self.assertIsNone(probe_by_id("auth-login-vacio"))
        self.assertIsNone(probe_by_id("auth-refresh-vacio"))
        self.assertIsNone(probe_by_id("auth-verify-sin-headers"))
        docs = probe_by_id("salud-docs")
        self.assertEqual(docs.path, "/docs")
        alias = probe_by_id("salud-docs-alias")
        self.assertEqual(alias.path, "/docs-spec/docs")
        oauth = probe_by_id("auth-oauth")
        self.assertEqual(oauth.path, "/oauth")
        refresh = probe_by_id("ses-refresh")
        self.assertEqual(refresh.path, "/refresh")
        spa = probe_by_id("spa-callback")
        self.assertEqual(spa.path, "/auth/callback")


class EnvExampleTest(unittest.TestCase):
    def test_example_has_autenticacion_names_and_deprecations(self):
        text = (ROOT / ".env.example").read_text()
        self.assertIn("CLAVE_UNICA_REDIRECT_URI=", text)
        self.assertIn("BASE_URL=", text)
        self.assertIn("AWS_ACCESS_KEY_ID=", text)
        self.assertIn("AWS_SECRET_ACCESS_KEY=", text)
        self.assertNotIn("AWS_PROFILE=", text)
        self.assertIn("Deprecadas", text)
        self.assertNotIn("materialize-cert-env", text)
        self.assertNotIn("cpat_local", text)


if __name__ == "__main__":
    unittest.main()
