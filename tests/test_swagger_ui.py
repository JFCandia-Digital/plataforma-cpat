"""Swagger UI: política consultable, sin magia. No necesita RDS ni el cluster."""

from __future__ import annotations

import os
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.smoke_catalog import evaluate, probe_by_id
from backend.swagger_policy import (
    LEGACY_SWAGGER_PATHS,
    csp_allows_swagger_ui,
    csp_header,
    openapi_app_config,
    talisman_csp,
)

ROOT = Path(__file__).resolve().parents[1]


class SwaggerPolicyTest(unittest.TestCase):
    def test_openapi_matches_devel_docs_not_docs_spec_prefix(self):
        cfg = openapi_app_config()
        self.assertEqual(cfg["OPENAPI_URL_PREFIX"], "/")
        self.assertEqual(cfg["OPENAPI_SWAGGER_UI_PATH"], "/docs")
        self.assertIn("cdn.jsdelivr.net", cfg["OPENAPI_SWAGGER_UI_URL"])

    def test_csp_admits_swagger_cdn_and_inline(self):
        with patch.dict(os.environ, {"ENVIRONMENT": "cert"}):
            ok, why = csp_allows_swagger_ui(csp_header())
            self.assertTrue(ok, why)
            self.assertIn("cdn.jsdelivr.net", csp_header(talisman_csp()))
            self.assertIn("connect-src", csp_header())

    def test_csp_without_swagger_drops_cdn_and_inline(self):
        # Producción (sin ENVIRONMENT o con otro valor) no sirve swagger-ui: CSP estricta
        for value in (None, "prod", "production"):
            env = {k: v for k, v in os.environ.items() if k != "ENVIRONMENT"}
            if value:
                env["ENVIRONMENT"] = value
            with patch.dict(os.environ, env, clear=True):
                header = csp_header()
            self.assertNotIn("unsafe-inline", header, value)
            self.assertNotIn("cdn.jsdelivr.net", header, value)
            self.assertIn("default-src 'self'", header, value)
            self.assertIn("frame-ancestors", header, value)

    def test_csp_self_only_is_the_blank_page(self):
        ok, why = csp_allows_swagger_ui("default-src 'self'")
        self.assertFalse(ok)
        self.assertIn("jsdelivr", why)

    def test_csp_connect_src_self_blocks_sourcemap(self):
        header = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "connect-src 'self'"
        )
        ok, why = csp_allows_swagger_ui(header)
        self.assertFalse(ok)
        self.assertIn("connect-src", why)

    def test_legacy_bookmark_paths(self):
        self.assertEqual(LEGACY_SWAGGER_PATHS, ("/docs-spec", "/docs-spec/docs"))

    def test_evaluate_404_explains_old_image(self):
        probe = probe_by_id("salud-docs")
        row = evaluate(probe, 404, "application/json", b'{"code":404,"status":"Not Found"}')
        self.assertFalse(row["ok"])
        self.assertIn("docs-spec", row["verdict"])

    def test_evaluate_200_without_jsdelivr_csp_fails(self):
        probe = probe_by_id("salud-docs")
        html = b'<html><title>CPAT API</title><script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist/swagger-ui-bundle.js"></script></html>'
        row = evaluate(
            probe,
            200,
            "text/html",
            html,
            headers={"Content-Security-Policy": "default-src 'self'"},
        )
        self.assertFalse(row["ok"])
        self.assertIn("jsdelivr", row["verdict"])

    def test_evaluate_200_with_policy_passes(self):
        probe = probe_by_id("salud-docs")
        html = b'<html><title>CPAT API</title><script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist/swagger-ui-bundle.js"></script></html>'
        # El smoke corre en cert, donde /docs está publicado
        with patch.dict(os.environ, {"ENVIRONMENT": "cert"}):
            header = csp_header()
        row = evaluate(
            probe,
            200,
            "text/html",
            html,
            headers={"Content-Security-Policy": header},
        )
        self.assertTrue(row["ok"], row.get("verdict"))

    def test_docs_point_to_policy(self):
        policy = (ROOT / "backend" / "swagger_policy.py").read_text(encoding="utf-8")
        self.assertIn("OPENAPI_SWAGGER_UI_PATH", policy)
        self.assertIn("cdn.jsdelivr.net", policy)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("/docs", readme)


if __name__ == "__main__":
    unittest.main()
