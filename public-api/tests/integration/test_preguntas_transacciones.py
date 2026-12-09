"""Preguntas y transacciones contra la base, más /ready con y sin base."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from public_api.main import create_app
from tests.integration.conftest import settings_api

PREGUNTAS = "/cpat/v1/preguntas-respuestas"
TRANSACCIONES = "/cpat/v1/transacciones"


def id_preguntas(respuesta: Any) -> list[int]:
    return [fila["id_pregunta"] for fila in respuesta.json()["data"]]


# --- preguntas y respuestas ---


def test_only_questions_with_api_key_ordered_by_sequence(client: TestClient) -> None:
    respuesta = client.get(PREGUNTAS)

    assert respuesta.status_code == 200
    # 20 no tiene llave_api (no sale aunque busqueda_api sea true); orden por secuencia, no por id.
    assert id_preguntas(respuesta) == [11, 18, 15, 22, 21]
    assert respuesta.json()["meta"]["total"] == 5


def test_without_api_key_or_search_flag(client: TestClient) -> None:
    pregunta = client.get(PREGUNTAS).json()["data"][0]

    assert "llave_api" not in pregunta
    assert "permite_busqueda" not in pregunta
    assert client.get(PREGUNTAS, params={"permite_busqueda": "No"}).status_code == 422


@pytest.mark.parametrize(
    ("tipo", "esperados"),
    [
        ("Otra Tramitación", {15, 18, 21, 22}),  # excluye solo_pa
        ("Procedimiento administrativo de función común", {11, 15, 21, 22}),  # excluye solo_tramite
        ("Procedimiento administrativo de función específica", {11, 15, 18, 21, 22}),  # las ve todas
    ],
)
def test_tipo_registro(client: TestClient, tipo: str, esperados: set[int]) -> None:
    assert set(id_preguntas(client.get(PREGUNTAS, params={"tipo_registro": tipo}))) == esperados


def test_alternatives_ordered_by_orden_alternativa(client: TestClient) -> None:
    pregunta = next(f for f in client.get(PREGUNTAS).json()["data"] if f["id_pregunta"] == 15)

    assert [a["id_alternativa"] for a in pregunta["alternativas"]] == [62, 61, 63]  # la NULL al final
    assert [a["descripcion"] for a in pregunta["alternativas"]] == ["No hay cobro", None, None]


@pytest.mark.parametrize("q", ["%", "_", "100%"])
def test_percent_and_underscore_are_literal(client: TestClient, q: str) -> None:
    assert id_preguntas(client.get(PREGUNTAS, params={"q": q})) == [21]


# --- transacciones ---


def tx(client: TestClient, **params: Any) -> Any:
    return client.get(TRANSACCIONES, params={"anio": 2025, **params})


def filas(respuesta: Any) -> list[tuple[int, str]]:
    return [(f["id"], f["canal"]) for f in respuesta.json()["data"]]


def test_by_institution_with_the_shape_of_the_function(client: TestClient) -> None:
    respuesta = tx(client, id_institucion=600, sort="codigo")

    assert respuesta.status_code == 200
    assert filas(respuesta) == [
        (102, "presencial"),
        (101, "digital"),
        (101, "presencial"),
        (107, "digital"),
    ]
    fila = respuesta.json()["data"][0]
    assert list(fila) == [
        "institucion",
        "id",
        "codigo",
        "nombre",
        "canal",
        "vigencia_canal",
        "meses",
        "total",
        "vigencia",
        "estado",
    ]
    assert fila["institucion"]["id"] == 600
    assert fila["institucion"]["nivel"] == "nivel_central"
    assert respuesta.json()["meta"]["anio"] == 2025


def test_tie_break_by_registro_and_canal(client: TestClient) -> None:
    """Todas las filas tienen el mismo `nombre_institucion`: el cursor las recorre por (id, canal)."""
    vistos: list[tuple[int, str]] = []
    params: dict[str, Any] = {"codigo_institucion": "PE-AGN-00600", "limit": 1}
    while True:
        respuesta = tx(client, **params)
        vistos += filas(respuesta)
        cuerpo = respuesta.json()
        if cuerpo["meta"]["next_cursor"] is None:
            break
        params = {**params, "cursor": cuerpo["meta"]["next_cursor"]}

    assert vistos == [(101, "digital"), (101, "presencial"), (102, "presencial"), (107, "digital")]


@pytest.mark.parametrize(
    ("params", "esperados"),
    [
        ({"id_institucion": 230}, [(103, "telefonico")]),
        ({"codigo_institucion": "pe-mun-00230"}, [(103, "telefonico")]),
        ({"id": 101, "id_institucion": 600}, [(101, "digital"), (101, "presencial")]),
        ({"codigo": " tr-agp-00001 ", "codigo_institucion": "PE-AGN-00600"}, [(101, "digital"), (101, "presencial")]),
        ({"id": 101, "id_institucion": 230}, []),  # el registro no es de esa institución
        ({"id": 101, "codigo_institucion": "PE-MUN-00230"}, []),
        ({"id": 999999, "id_institucion": 600}, []),
        ({"codigo_institucion": "PE-NOX-00000"}, []),
        ({"codigo_institucion": "PE-AGN-00600", "id_institucion": 230}, []),
        ({"id_institucion": 600, "canal": "presencial"}, [(101, "presencial"), (102, "presencial")]),
        ({"id_institucion": 600, "vigencia_canal": "no_vigente"}, [(107, "digital")]),
    ],
)
def test_scope_and_filters(client: TestClient, params: dict[str, Any], esperados: list[tuple[int, str]]) -> None:
    respuesta = tx(client, sort="codigo", **params)

    assert respuesta.status_code == 200
    assert sorted(filas(respuesta)) == sorted(esperados)
    assert respuesta.json()["meta"]["total"] == len(esperados)


def test_totals_and_months(client: TestClient) -> None:
    por_id = {f["id"]: f for f in tx(client, id_institucion=600).json()["data"]}

    assert por_id[102]["total"] == 30
    assert por_id[102]["meses"][5] == {"mes": "junio", "cantidad": 5}
    assert por_id[102]["meses"][6] == {"mes": "julio", "cantidad": None}
    assert por_id[107]["total"] is None
    assert por_id[102]["vigencia"] == "vigente"
    assert (por_id[107]["vigencia"], por_id[107]["estado"]) == ("no_vigente", "Eliminado")


def test_sort_by_total_puts_null_last(client: TestClient) -> None:
    respuesta = tx(client, codigo_institucion="PE-AGN-00600", sort="-total")

    assert [f["total"] for f in respuesta.json()["data"]] == [120, 120, 30, None]


@pytest.mark.parametrize("params", [{"canal": "digital"}, {"id": 101}, {"codigo": "TR-AGP-00001"}])
def test_without_institution_is_400(client: TestClient, params: dict[str, Any]) -> None:
    """La institución es obligatoria, también para un registro."""
    respuesta = tx(client, **params)

    assert respuesta.status_code == 400
    assert respuesta.json()["errors"][0]["parameter"] == "id_institucion"


@pytest.mark.parametrize(
    "parametro", ["tipo_institucion", "nombre_institucion", "nombre", "estado", "nivel_institucion"]
)
def test_removed_parameters_are_422(client: TestClient, parametro: str) -> None:
    respuesta = tx(client, id_institucion=600, **{parametro: "x"})

    assert respuesta.status_code == 422
    assert respuesta.json()["errors"][0]["parameter"] == parametro


def test_statement_timeout_is_503(client: TestClient) -> None:
    respuesta = tx(client, codigo_institucion="PE-LEN-00999")

    assert respuesta.status_code == 503
    assert respuesta.json()["code"] == "service_unavailable"
    assert respuesta.headers["retry-after"] == "30"


# --- /ready ---


def test_ready_with_database(client: TestClient) -> None:
    assert client.get("/ready").status_code == 200


def test_ready_without_database(base: dict[str, Any]) -> None:
    with TestClient(create_app(settings_api(base, db_port=1))) as client:
        respuesta = client.get("/ready")

    assert respuesta.status_code == 503
