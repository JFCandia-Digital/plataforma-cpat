"""Swagger UI: política consultable, sin magia. No necesita RDS ni el cluster."""

from __future__ import annotations

import os
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.swagger_policy import (
    LEGACY_SWAGGER_PATHS,
    csp_allows_swagger_ui,
    csp_header,
    openapi_app_config,
    talisman_csp,
)

ROOT = Path(__file__).resolve().parents[2]


class SwaggerPolicyTest(unittest.TestCase):
    def test_openapi_matches_devel_docs_not_docs_spec_prefix(self):
        with patch.dict(os.environ, {"ENVIRONMENT": "devel"}):
            cfg = openapi_app_config()
        self.assertEqual(cfg["OPENAPI_URL_PREFIX"], "/")
        self.assertEqual(cfg["OPENAPI_SWAGGER_UI_PATH"], "/docs")
        self.assertIn("cdn.jsdelivr.net", cfg["OPENAPI_SWAGGER_UI_URL"])

    def test_cert_does_not_publish_swagger(self):
        with patch.dict(os.environ, {"ENVIRONMENT": "cert"}):
            cfg = openapi_app_config()
            header = csp_header()
        self.assertNotIn("OPENAPI_SWAGGER_UI_PATH", cfg)
        self.assertNotIn("cdn.jsdelivr.net", header)
        self.assertNotIn("unsafe-inline", header)

    def test_csp_admits_swagger_cdn_and_inline(self):
        with patch.dict(os.environ, {"ENVIRONMENT": "local"}):
            ok, why = csp_allows_swagger_ui(csp_header())
            self.assertTrue(ok, why)
            self.assertIn("cdn.jsdelivr.net", csp_header(talisman_csp()))
            self.assertIn("connect-src", csp_header())

    def test_csp_without_swagger_drops_cdn_and_inline(self):
        for value in (None, "cert", "prod", "production"):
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

    def test_docs_point_to_policy(self):
        policy = (ROOT / "backend" / "swagger_policy.py").read_text(encoding="utf-8")
        self.assertIn("OPENAPI_SWAGGER_UI_PATH", policy)
        self.assertIn('in ("local", "dev", "devel")', policy)


if __name__ == "__main__":
    unittest.main()
