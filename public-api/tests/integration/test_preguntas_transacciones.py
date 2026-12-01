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


def test_permite_busqueda_follows_busqueda_api(client: TestClient) -> None:
    datos = {f["id_pregunta"]: f["permite_busqueda"] for f in client.get(PREGUNTAS).json()["data"]}

    assert datos == {11: "Sí", 15: "Sí", 18: "Sí", 21: "No", 22: "No"}
    assert id_preguntas(client.get(PREGUNTAS, params={"permite_busqueda": "No"})) == [22, 21]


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


def test_only_validated_rows_without_hidden_fields(client: TestClient) -> None:
    respuesta = tx(client, tipo_institucion="Nivel central", sort="codigo")

    assert respuesta.status_code == 200
    filas = respuesta.json()["data"]
    # Las de validado_autoridad NULL o 'No' no salen; la institución 999 (nivel central) sí.
    assert [(f["id"], f["canal"]) for f in filas] == [
        (102, "Canal presencial"),
        (101, "Canal digital"),
        (101, "Canal presencial"),
        (107, "Canal digital"),
        (900, "Canal digital"),
    ]
    ocultos = {"validado_autoridad", "validado_ctd", "tipo_institucion", "sigla", "region", "grupo_ltd"}
    assert not ocultos & set(filas[0])
    assert set(filas[0]["institucion"]) == {"codigo", "nombre", "nivel", "ministerio", "codigo_ministerio"}


def test_tie_break_by_registro_and_canal(client: TestClient) -> None:
    """El stub devuelve las filas en otro orden: el cursor las recorre por (id_registro, canal)."""
    vistos: list[tuple[int, str]] = []
    params: dict[str, Any] = {"codigo_institucion": "PE-AGN-00600", "limit": 1}
    while True:
        cuerpo = tx(client, **params).json()
        vistos += [(f["id"], f["canal"]) for f in cuerpo["data"]]
        if cuerpo["meta"]["next_cursor"] is None:
            break
        params = {**params, "cursor": cuerpo["meta"]["next_cursor"]}

    assert vistos == [
        (101, "Canal digital"),
        (101, "Canal presencial"),
        (102, "Canal presencial"),
        (107, "Canal digital"),
    ]


def test_municipalities_and_by_registro(client: TestClient) -> None:
    assert [f["id"] for f in tx(client, tipo_institucion="Municipalidad").json()["data"]] == [103]
    por_registro = tx(client, id=101).json()["data"]
    assert {f["id"] for f in por_registro} == {101}
    assert {f["canal"] for f in por_registro} == {"Canal digital", "Canal presencial"}


def test_sin_informacion_total(client: TestClient) -> None:
    beca = next(f for f in tx(client, tipo_institucion="Nivel central").json()["data"] if f["id"] == 102)

    assert beca["total"] == {"cantidad": 30, "sin_informacion": False}
    assert beca["meses"][6]["sin_informacion"] is True


def test_ambiguous_institution_name_is_400(client: TestClient) -> None:
    respuesta = tx(client, nombre_institucion="Servicio Repetido")

    assert respuesta.status_code == 400
    assert respuesta.json()["errors"][0]["parameter"] == "nombre_institucion"


def test_statement_timeout_is_503(client: TestClient) -> None:
    respuesta = tx(client, codigo_institucion="PE-LEN-00999")

    assert respuesta.status_code == 503
    assert respuesta.json()["code"] == "service_unavailable"
    assert respuesta.headers["retry-after"] == "30"


def test_unknown_institution_is_404(client: TestClient) -> None:
    assert tx(client, codigo_institucion="PE-NOX-00000").status_code == 404


# --- /ready ---


def test_ready_with_database(client: TestClient) -> None:
    assert client.get("/ready").status_code == 200


def test_ready_without_database(base: dict[str, Any]) -> None:
    with TestClient(create_app(settings_api(base, db_port=1))) as client:
        respuesta = client.get("/ready")

    assert respuesta.status_code == 503
