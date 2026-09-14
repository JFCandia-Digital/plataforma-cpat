import json
import os
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from cpat_api.smoke import _bind, _coerce_json_ids, _format_json_body, _operate_ctx
from cpat_api.smoke_catalog import (
    DOC_POST_BODY,
    Probe,
    evaluate,
    missing_required_fields,
    probe_by_id,
)


def _write_probe(**kwargs) -> Probe:
    base = dict(
        id="t-write",
        group="t",
        title="t",
        method="POST",
        path="/x",
        kind="jwt",
        flow="f",
        why="w",
        json_body={"correo": "no-es-email"},
    )
    base.update(kwargs)
    return Probe(**base)


class MissingRequiredFieldsTest(unittest.TestCase):
    def test_nested_errors_json(self):
        text = json.dumps({"errors": {"json": {"nombre": ["Missing data for required field."]}}})
        self.assertEqual(missing_required_fields(text), ["nombre"])
        self.assertEqual(missing_required_fields(text, {"nombre": "x"}), [])

    def test_messages_json_webargs(self):
        text = json.dumps(
            {"status": "422 UNPROCESSABLE ENTITY", "messages": {"json": {"fecha_inicio": ["Missing data for required field."]}}}
        )
        self.assertEqual(missing_required_fields(text, {}), ["fecha_inicio"])

    def test_campo_obligatorio_ignored_when_key_was_sent(self):
        text = json.dumps({"publication_date": ["Campo publication_date es obligatorio"]})
        self.assertEqual(missing_required_fields(text, {}), ["publication_date"])
        self.assertEqual(missing_required_fields(text, {"publication_date": ""}), [])

    def test_plain_text_campo(self):
        self.assertEqual(
            missing_required_fields("Campo doc_description es obligatorio", {}),
            ["doc_description"],
        )


class SmokeBindCoerceTest(unittest.TestCase):
    def test_format_keeps_string_coerce_makes_int(self):
        body = _format_json_body(
            {"oae_id": "{oae}", "nombre": "x"},
            {"oae": "578", "rut": "", "perfil": "", "jwt": ""},
        )
        self.assertEqual(body["oae_id"], "578")
        self.assertEqual(_coerce_json_ids(body)["oae_id"], 578)

    def test_user_create_oae_id_is_int_after_bind(self):
        probe = probe_by_id("adm-usuarios-post")
        bound = _bind(probe, {"rut": "44444444", "oae": "578", "perfil": "1", "jwt": ""})
        self.assertEqual(bound.json_body["oae_id"], 578)
        self.assertEqual(bound.json_body["correo"], "no-es-email")

    def test_non_operate_stays_locked_with_edited_body(self):
        probe = probe_by_id("car-integracion-post")
        filled = Probe(**{**probe.__dict__, "json_body": {"tramite_id": 1}})
        ctx = {"jwt": "not-a-real-jwt", "rut": "44444444", "oae": "578", "perfil": "1"}
        self.assertEqual(_operate_ctx(filled, ctx), {})


class SmokeEvaluateMissingTest(unittest.TestCase):
    def test_authed_write_names_missing_fields(self):
        probe = _write_probe()
        body = json.dumps({"nombres": ["Missing data for required field."]}).encode()
        row = evaluate(probe, 400, "application/json", body, authed=True)
        self.assertFalse(row["ok"])
        self.assertIn("nombres", row["missing_fields"])
        self.assertIn("nombres", row["verdict"])

    def test_empty_publication_date_is_schema_ok(self):
        probe = _write_probe(kind="gap_write", json_body=dict(DOC_POST_BODY))
        body = json.dumps({"publication_date": ["Campo publication_date es obligatorio"]}).encode()
        row = evaluate(probe, 400, "application/json", body, authed=True)
        self.assertTrue(row["ok"])
        self.assertEqual(row["missing_fields"], [])
        self.assertIn("no se escribe", row["verdict"])


class SmokeUiJsTest(unittest.TestCase):
    def test_inline_js_parses(self):
        import shutil
        import subprocess
        import tempfile

        from cpat_api.smoke_ui import JS, _probes_html

        self.assertNotIn("});\n        .then(", JS)
        node = shutil.which("node")
        if node:
            with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as fh:
                fh.write(JS)
                path = fh.name
            try:
                proc = subprocess.run([node, "--check", path], capture_output=True, text=True)
            finally:
                os.unlink(path)
            self.assertEqual(proc.returncode, 0, proc.stderr)

        html = _probes_html(
            {
                "rows": [
                    {
                        "id": "adm-usuarios-post",
                        "group": "Administración",
                        "title": "Alta",
                        "method": "POST",
                        "ok": False,
                        "request_body": {"nombre": "x", "oae_id": 578},
                        "missing_fields": ["correo"],
                    }
                ]
            }
        )
        self.assertNotIn('data-default-body="{\n', html)
        self.assertIn("data-default-body=", html)


class MeterScopeTest(unittest.TestCase):
    def test_tab_meter_ignores_other_tabs(self):
        from cpat_api.smoke_ui import meter_stats

        result = {
            "meter_scope": "puerta",
            "expected": 2,
            "elapsed_s": 1.2,
            "rows": [
                {"id": "salud-health", "ok": True, "warn": False, "kind": "public", "group": "salud"},
                {"id": "ses-whoami", "ok": True, "warn": False, "kind": "session200", "group": "Sesión"},
                {"id": "infra-redis", "ok": False, "group": "Redis y workers"},
            ],
        }
        stats = meter_stats(result, running=True)
        self.assertEqual(stats["done"], 1)
        self.assertEqual(stats["expected"], 2)
        self.assertEqual(stats["pending"], 1)
        self.assertEqual(stats["failed"], 0)
        self.assertIn("Puerta", stats["summary"])
        self.assertIn("Puerta", stats["wait"])
        self.assertIn("esta pestaña", stats["wait"])

    def test_prepare_tab_run_drops_only_that_tab(self):
        from cpat_api import smoke

        prev = smoke._LAST
        try:
            smoke._LAST = {
                "rows": [
                    {"id": "salud-health", "ok": True, "kind": "public", "group": "salud"},
                    {"id": "ses-transacciones", "ok": True, "kind": "session200", "group": "Sesión"},
                ],
                "expected": 99,
                "meter_scope": "all",
            }
            smoke._prepare_scope_run("puerta")
            ids = [r["id"] for r in smoke._LAST["rows"]]
            self.assertNotIn("salud-health", ids)
            self.assertIn("ses-transacciones", ids)
            self.assertEqual(smoke._LAST["meter_scope"], "puerta")
            self.assertEqual(smoke._LAST["expected"], smoke.expected_count("puerta"))
            self.assertGreater(smoke._LAST["expected"], 0)
        finally:
            smoke._LAST = prev

    def test_expected_puerta_matches_catalog(self):
        from cpat_api.smoke import expected_count
        from cpat_api.smoke_catalog import HTTP_PROBES, tab_for

        self.assertEqual(
            expected_count("puerta"),
            sum(1 for p in HTTP_PROBES if tab_for(p) == "puerta"),
        )


if __name__ == "__main__":
    unittest.main()
