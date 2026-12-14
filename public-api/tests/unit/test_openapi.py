"""La spec: la servida es la versionada, documentación encendida o apagada, licencia, 304, Problem y headers."""

import ast
import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from public_api.core.context import request_id_var
from public_api.core.errors import PROBLEM_MEDIA_TYPE, ErrorCode, problem_body
from public_api.main import create_app
from public_api.spec import SPEC_PATH, render_spec
from tests.conftest import make_settings

SRC = Path(__file__).resolve().parents[2] / "src" / "public_api"


@pytest.fixture(scope="module")
def spec() -> dict[str, Any]:
    resultado: dict[str, Any] = json.loads(render_spec())
    return resultado


def operaciones(spec: dict[str, Any]) -> list[dict[str, Any]]:
    return [operacion for metodos in spec["paths"].values() for operacion in metodos.values()]


def test_served_spec_is_the_versioned_one(client: TestClient) -> None:
    assert client.get("/openapi.json").json() == json.loads(SPEC_PATH.read_text(encoding="utf-8"))


# --- documentación encendida o apagada ---


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_docs_on_by_default_in_production(path: str) -> None:
    settings = make_settings(environment="production")

    assert settings.docs_enabled
    assert TestClient(create_app(settings)).get(path).status_code == 200


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_docs_can_be_turned_off(path: str) -> None:
    client = TestClient(create_app(make_settings(environment="production", docs_enabled=False)))

    assert client.get(path).status_code == 404


# --- alcance de la spec ---


def test_spec_only_has_public_api_routes(spec: dict[str, Any]) -> None:
    assert spec["info"]["title"] == "CPAT API pública"
    assert spec["info"]["version"] == "1.0.0"
    assert all(path.startswith("/api/v1/") for path in spec["paths"])
    assert len(spec["paths"]) == 8


def test_no_module_imports_backend() -> None:
    for archivo in SRC.rglob("*.py"):
        for nodo in ast.walk(ast.parse(archivo.read_text(encoding="utf-8"))):
            if isinstance(nodo, ast.Import):
                modulos = [alias.name for alias in nodo.names]
            elif isinstance(nodo, ast.ImportFrom):
                modulos = [nodo.module or ""]
            else:
                continue
            assert not any(m == "backend" or m.startswith("backend.") for m in modulos), archivo


# --- info, servidor y tags ---


def test_license_terms_and_servers(spec: dict[str, Any]) -> None:
    assert spec["info"]["license"] == {
        "name": "CC BY 4.0",
        "url": "https://creativecommons.org/licenses/by/4.0/deed.es",
    }
    assert spec["info"]["termsOfService"].startswith("https://")
    assert spec["servers"] == [
        {
            "url": "/",
            "description": "El mismo dominio desde el que se lee esta spec (staging o production).",
            "x-internal": False,
        }
    ]
    assert [tag["name"] for tag in spec["tags"]] == [
        "instituciones",
        "registros",
        "transacciones",
        "preguntas-respuestas",
    ]
    assert all(tag["description"] for tag in spec["tags"])


# --- cada operación ---


def test_every_operation_declares_304_and_conditional_headers(spec: dict[str, Any]) -> None:
    for operacion in operaciones(spec):
        assert "content" not in operacion["responses"]["304"]
        assert "ETag" in operacion["responses"]["304"]["headers"]
        nombres = [p.get("name") or p["$ref"] for p in operacion["parameters"]]
        assert {"If-None-Match", "If-Modified-Since", "#/components/parameters/X-Client-Id"} <= set(nombres)


def test_errors_are_problem_json_only(spec: dict[str, Any]) -> None:
    for operacion in operaciones(spec):
        for status in ("400", "404", "422", "429", "500", "503"):
            respuesta = operacion["responses"][status]
            assert list(respuesta["content"]) == [PROBLEM_MEDIA_TYPE], (operacion["operationId"], status)
            assert respuesta["content"][PROBLEM_MEDIA_TYPE]["schema"] == {"$ref": "#/components/schemas/Problem"}
        assert "Retry-After" in operacion["responses"]["429"]["headers"]
    assert "HTTPValidationError" not in spec["components"]["schemas"]


def test_success_headers_are_documented(spec: dict[str, Any]) -> None:
    esperados = {"X-Request-ID", "RateLimit-Limit", "RateLimit-Remaining", "RateLimit-Reset", "ETag"}
    esperados |= {"Last-Modified", "Cache-Control", "Access-Control-Allow-Origin"}

    assert esperados | {"Retry-After"} == set(spec["components"]["headers"])
    for operacion in operaciones(spec):
        assert set(operacion["responses"]["200"]["headers"]) == esperados


def test_operations_have_ids_summaries_and_tags(spec: dict[str, Any]) -> None:
    for operacion in operaciones(spec):
        assert operacion["operationId"].islower()
        assert operacion["summary"]
        assert operacion["description"]
        assert len(operacion["tags"]) == 1


# --- Problem (RFC 9457) ---


def test_problem_schema_follows_rfc_9457(spec: dict[str, Any]) -> None:
    problem = spec["components"]["schemas"]["Problem"]
    estandar = {"type", "title", "status", "detail", "instance"}
    extensiones = {"code", "request_id", "errors"}

    assert set(problem["properties"]) == estandar | extensiones
    assert set(problem["required"]) == estandar | extensiones
    assert "ProblemError" in spec["components"]["schemas"]


def test_problem_schema_matches_the_real_body() -> None:
    token = request_id_var.set("pedido-123456")
    try:
        body = problem_body(ErrorCode.BAD_REQUEST, "detalle", "/api/v1/registros")
    finally:
        request_id_var.reset(token)

    spec = json.loads(render_spec())
    assert set(body) == set(spec["components"]["schemas"]["Problem"]["properties"])


# --- formatos ---


def esquemas(nodo: Any) -> list[dict[str, Any]]:
    if isinstance(nodo, list):
        return [s for item in nodo for s in esquemas(item)]
    if not isinstance(nodo, dict):
        return []
    return [nodo, *(s for valor in nodo.values() for s in esquemas(valor))]


def test_integers_have_format_and_dates_have_max_length(spec: dict[str, Any]) -> None:
    todos = esquemas(spec)
    enteros = [s for s in todos if s.get("type") == "integer"]
    fechas = [s for s in todos if s.get("format") in ("date", "date-time")]

    assert enteros
    assert all(s["format"] in ("int32", "int64") for s in enteros)
    assert fechas
    assert all(s["maxLength"] == (10 if s["format"] == "date" else 35) for s in fechas)


def test_totals_are_int64(spec: dict[str, Any]) -> None:
    total = spec["components"]["schemas"]["CursorMeta"]["properties"]["total"]["anyOf"][0]
    registro = spec["components"]["schemas"]["RegistroResponse"]["properties"]
    total_transaccion = spec["components"]["schemas"]["TransaccionResponse"]["properties"]["total"]["anyOf"][0]

    assert total["format"] == "int64"
    assert total_transaccion["format"] == "int64"
    assert registro["id"]["format"] == "int32"
    assert registro["id_codificador"]["anyOf"][0]["format"] == "int64"
