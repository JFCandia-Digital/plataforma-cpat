import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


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
        self.assertIn('@blp.route("/auth/callback")', text)
        self.assertIn('@blp.route("/refresh"', text)
        self.assertIn("auth/waiting?code={code}", text)
        self.assertIn('@blp.route("/auth/exchange", methods=["POST"])', text)
        self.assertNotIn("token={access_token}", text)  # los tokens no vuelven a la URL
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
        self.assertIn('"/sesion/acceso"', text)
        self.assertNotIn('"sesion_acceso"', text.split("endpoints_publicos", 1)[1].split("if docs_habilitados", 1)[0])
        self.assertIn("from backend.auth_local import bp as auth_local_bp", text)
        self.assertIn("app.register_blueprint(auth_local_bp)", text)
        self.assertIn("cpat_auth_local.local_login", text)
        self.assertNotIn("# app.register_blueprint(auth_local_bp)", text)
        self.assertNotIn("options=-csearch_path", text)
        self.assertIn("SET search_path TO cpat", text)
        self.assertNotIn("from backend.auth import", text)
        policy = (ROOT / "backend" / "swagger_policy.py").read_text()
        self.assertIn('OPENAPI_URL_PREFIX = "/"', policy)
        self.assertIn('OPENAPI_SWAGGER_UI_PATH = "/docs"', policy)

    @unittest.skip("Los values de Helm se migraron a infra-ctw-cpat")
    def test_helm_publishes_oauth_callback_not_auth_login(self):
        text = (ROOT / "infra" / "helm" / "values-cpat-api-cert.yaml").read_text()
        self.assertIn("/oauth", text)
        self.assertIn("/auth/callback", text)
        self.assertIn("/refresh", text)
        self.assertNotIn("/docs", text)
        self.assertNotIn("/docs-spec", text)
        self.assertNotIn("/openapi.json", text)
        self.assertNotIn("/auth/login", text)
        self.assertNotIn("/auth/verify", text)
        self.assertIn("BASE_URL: https://cpat.cert.digital.gob.cl/", text)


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
