"""
Endurecimiento de autenticación (hallazgos F21, F22 y F25).
"""

import datetime
import hashlib
import os
import sys
import time
import types
import unittest
from unittest import mock

import jwt as pyjwt
from flask import Flask
from flask_jwt_extended import JWTManager, create_refresh_token

try:
    import weasyprint  # noqa: F401
except OSError:
    # macOS sin pango/gobject (brew install pango): create_app importa los generadores de reportes
    _urls = types.ModuleType("weasyprint.urls")
    _urls.URLFetcher = type("URLFetcher", (), {})
    _weasy = types.ModuleType("weasyprint")
    _weasy.HTML, _weasy.urls = mock.MagicMock(), _urls
    sys.modules.update({"weasyprint": _weasy, "weasyprint.urls": _urls})

from backend.modules.autenticacion.routes import autenticacion  # noqa: E402

SECRETO = "k" * 40  # solo de prueba: basta con superar los 32 bytes
ACCESS = datetime.timedelta(minutes=20)


class FakeCache:
    def __init__(self):
        self.datos = {}

    def get(self, key):
        return self.datos.get(key)

    def set(self, key, value, timeout=None):
        self.datos[key] = (value, timeout)
        return True

    def add(self, key, value, timeout=None):
        if key in self.datos:
            return False
        self.datos[key] = (value, timeout)
        return True

    def delete(self, key):
        return self.datos.pop(key, None) is not None


class CacheValores(FakeCache):
    """get devuelve el valor guardado (sin el timeout)."""

    def get(self, key):
        item = self.datos.get(key)
        return item[0] if item else None


def make_app():
    app = Flask(__name__)
    app.config.update(JWT_SECRET_KEY=SECRETO, JWT_ACCESS_TOKEN_EXPIRES=ACCESS)
    JWTManager(app)
    app.add_url_rule("/auth/exchange", view_func=autenticacion.exchange, methods=["POST"])
    app.add_url_rule("/refresh", view_func=autenticacion.refresh, methods=["POST"])
    app.add_url_rule("/logout", view_func=autenticacion.logout, methods=["POST"])
    return app


class ExchangeTest(unittest.TestCase):
    """F25: el código de un solo uso solo se canjea con la cookie del navegador que hizo el callback."""

    def setUp(self):
        self.cache = CacheValores()
        patcher = mock.patch.object(autenticacion, "cache", self.cache)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.client = make_app().test_client()
        self.cache.set("auth_code:abc", {"rut": "11111111", "nonce": "n0nce"}, 60)

    def canjear(self, cookie=None, code="abc"):
        if cookie is not None:
            self.client.set_cookie(autenticacion.EXCHANGE_COOKIE, cookie)
        return self.client.post("/auth/exchange", json={"code": code})

    def test_sin_cookie(self):
        response = self.canjear()
        self.assertEqual(response.status_code, 400)
        self.assertNotIn("access_token", response.get_json())

    def test_cookie_distinta(self):
        self.assertEqual(self.canjear("otra").status_code, 400)

    def test_codigo_de_un_solo_uso_aunque_falle_la_cookie(self):
        self.canjear("otra")
        self.assertEqual(self.canjear("n0nce").status_code, 400)

    def test_cookie_correcta(self):
        response = self.canjear("n0nce")
        self.assertEqual(response.status_code, 200)
        cuerpo = response.get_json()
        self.assertEqual(cuerpo["rut"], "11111111")
        self.assertIn("access_token", cuerpo)
        self.assertIn(f"{autenticacion.EXCHANGE_COOKIE}=;", response.headers.get("Set-Cookie"))
        self.assertEqual(self.canjear("n0nce").status_code, 400)  # segundo canje

    def test_codigo_con_formato_anterior(self):
        # códigos emitidos antes del despliegue (solo el rut) no se aceptan
        self.cache.set("auth_code:viejo", "11111111", 60)
        self.assertEqual(self.canjear("n0nce", code="viejo").status_code, 400)


class RevocacionTest(unittest.TestCase):
    """F21: la marca de revocación sobrevive a todo access token emitido en la sesión."""

    def setUp(self):
        self.cache = FakeCache()
        patcher = mock.patch.object(autenticacion, "cache", self.cache)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.app = make_app()

    def refresh_token(self, segundos):
        with self.app.app_context():
            return create_refresh_token(
                identity="11111111",
                additional_claims={"sid": "s1"},
                expires_delta=datetime.timedelta(seconds=segundos),
            )

    def test_ttl_minimo_es_la_vida_del_access(self):
        with self.app.app_context():
            self.assertEqual(autenticacion._ttl_revocacion(60), 1200)
            self.assertEqual(autenticacion._ttl_revocacion(5000), 5000)
            self.assertEqual(autenticacion._ttl_revocacion(0), 1200)

    def test_logout_al_final_de_la_sesion(self):
        token = self.refresh_token(300)
        response = self.app.test_client().post("/logout", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(response.status_code, 200)
        _, ttl = self.cache.datos["sesion_revocada:s1"]
        self.assertGreaterEqual(ttl, ACCESS.total_seconds())

    def test_refresh_no_emite_access_mas_alla_de_la_sesion(self):
        token = self.refresh_token(300)
        with mock.patch.object(autenticacion.UsuariosRepositorio, "verificar_usuario", return_value={"rut": 1}):
            response = self.app.test_client().post("/refresh", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(response.status_code, 200)
        cuerpo = response.get_json()
        exp_access = pyjwt.decode(cuerpo["access_token"], SECRETO, algorithms=["HS256"])["exp"]
        exp_refresh = pyjwt.decode(token, SECRETO, algorithms=["HS256"])["exp"]
        self.assertLessEqual(exp_access, exp_refresh)
        self.assertLess(exp_access - time.time(), ACCESS.total_seconds())


class JwtSecretTest(unittest.TestCase):
    """F22: sin literal fijo para la clave HMAC."""

    def secreto(self, **entorno):
        from backend.app import create_app

        with mock.patch.dict(os.environ, entorno), mock.patch("backend.app.load_dotenv"):
            return create_app().config["JWT_SECRET_KEY"]

    def test_sin_secreto_falla_en_todos_los_ambientes(self):
        # local incluido: una clave por proceso dejaría tokens que un worker emite y el otro rechaza
        for ambiente in ("local", "staging", "cert", "prod", ""):
            for vacio in ("", "  "):
                with self.assertRaises(RuntimeError, msg=(ambiente, vacio)):
                    self.secreto(ENVIRONMENT=ambiente, JWT_SECRET_KEY=vacio)

    def test_sin_secreto_no_cae_a_ningun_literal(self):
        with mock.patch.dict(os.environ, {"ENVIRONMENT": "local"}):
            os.environ.pop("JWT_SECRET_KEY", None)
            with self.assertRaises(RuntimeError):
                self.secreto()

    def test_misma_clave_en_cada_create_app(self):
        # gunicorn llama create_app en cada worker: todos deben firmar con la misma clave
        self.assertEqual(
            self.secreto(ENVIRONMENT="local", JWT_SECRET_KEY="dev"),
            self.secreto(ENVIRONMENT="local", JWT_SECRET_KEY="dev"),
        )

    def test_secreto_corto_se_deriva(self):
        self.assertEqual(self.secreto(ENVIRONMENT="cert", JWT_SECRET_KEY="dev"), hashlib.sha256(b"dev").hexdigest())

    def test_secreto_largo_se_usa_tal_cual(self):
        self.assertEqual(self.secreto(ENVIRONMENT="cert", JWT_SECRET_KEY=SECRETO), SECRETO)


class HookUsuarioInactivoTest(unittest.TestCase):
    """F27: el hook de app.py rechaza a usuarios desactivados aunque su token siga vigente.
    validar_edicion_usuario depende de esto: quien se autoedita siempre está activo."""

    def pedir(self, activo):
        import backend.app as app_module
        from flask_jwt_extended import create_access_token

        with mock.patch.dict(os.environ, {"ENVIRONMENT": "cert", "JWT_SECRET_KEY": SECRETO}):
            with mock.patch("backend.app.load_dotenv"):
                app = app_module.create_app()
        with app.app_context():
            token = create_access_token(identity="11111111", additional_claims={"sid": "s1"})
        cursor = mock.MagicMock()
        cursor.fetchone.side_effect = [(1,) if activo else None, None]
        conector = mock.MagicMock()
        conector.return_value.__enter__.return_value = cursor
        with (
            mock.patch.object(app_module, "DbConnector", conector),
            mock.patch.object(app_module.cache, "get", return_value=None),
        ):
            response = app.test_client().get(
                "/usuarios/11111111",
                headers={"Authorization": f"Bearer {token}", "rut": "11111111", "perfil": "2", "oae": "10"},
            )
        return response, cursor

    def test_usuario_inactivo(self):
        response, cursor = self.pedir(activo=False)
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.get_json()["error"], "usuario_inactivo")
        self.assertIn("estado is true", cursor.execute.call_args_list[0].args[0])

    def test_usuario_activo_sigue_al_chequeo_de_asignacion(self):
        response, cursor = self.pedir(activo=True)
        self.assertEqual(response.status_code, 403)  # el cursor simulado no tiene la asignación (perfil, oae)
        self.assertEqual(response.get_json()["error"], "perfil_invalido")
        self.assertEqual(cursor.execute.call_count, 2)


if __name__ == "__main__":
    unittest.main()
