"""GET /cpat/v1/transacciones con el repositorio reemplazado por un fake."""

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from public_api.repositories.transacciones import LlamadaFuncion, TransaccionesRepository
from tests.fakes import INSTITUCION, FakeTransaccionesRepository, fila_transaccion

URL = "/cpat/v1/transacciones"
ANIO_ACTUAL = datetime.now(ZoneInfo("America/Santiago")).year
CAMPOS = [
    "institucion",
    "id",
    "codigo",
    "nombre",
    "canal",
    "vigencia_canal",
    "meses",
    "total",
    "estado_transaccion",
    "estado",
]


def usar(app: FastAPI, repo: FakeTransaccionesRepository) -> FakeTransaccionesRepository:
    app.dependency_overrides[TransaccionesRepository] = lambda: repo
    return repo


@pytest.fixture
def fake(app: FastAPI) -> FakeTransaccionesRepository:
    return usar(app, FakeTransaccionesRepository([fila_transaccion()]))


def get(client: TestClient, **params: Any) -> Any:
    return client.get(URL, params={"anio": 2025, **params})


def llamada(fake: FakeTransaccionesRepository) -> LlamadaFuncion:
    return fake.pedidos[0].consulta.llamada


@pytest.mark.parametrize("nivel", ["nivel_central", "municipalidad"])
def test_by_level(client: TestClient, fake: FakeTransaccionesRepository, nivel: str) -> None:
    assert get(client, nivel_institucion=nivel).status_code == 200

    assert llamada(fake) == LlamadaFuncion(anio=2025, nivel_institucion=nivel)
    assert fake.busquedas == []


def test_by_institution_id(client: TestClient, fake: FakeTransaccionesRepository) -> None:
    assert get(client, id_institucion=604).status_code == 200

    assert llamada(fake) == LlamadaFuncion(anio=2025, id_institucion=604)


def test_by_institution_code_looks_up_its_id(client: TestClient, fake: FakeTransaccionesRepository) -> None:
    assert get(client, codigo_institucion="pe-sup-00604", nivel_institucion="municipalidad").status_code == 200

    assert fake.busquedas == ["pe-sup-00604"]
    # El nivel va igual: la función usa la institución, que viene primero.
    assert llamada(fake) == LlamadaFuncion(anio=2025, nivel_institucion="municipalidad", id_institucion=604)


def test_by_record_goes_to_the_function_with_its_institution(
    client: TestClient, fake: FakeTransaccionesRepository
) -> None:
    assert get(client, id=6, codigo="TR-1", id_institucion=604).status_code == 200

    assert llamada(fake) == LlamadaFuncion(anio=2025, id_institucion=604, id_registro=6, codigo_registro="TR-1")


@pytest.mark.parametrize(
    ("params", "instituciones"),
    [
        ({"codigo_institucion": "NO-EXISTE"}, []),
        ({"codigo_institucion": "PE-SUP-00604", "id_institucion": 1}, [{"id": 604, "codigo": "PE-SUP-00604"}]),
    ],
)
def test_unknown_or_mismatched_institution_is_empty_200_without_calling_the_function(
    client: TestClient, app: FastAPI, params: dict[str, Any], instituciones: list[dict[str, Any]]
) -> None:
    repo = usar(app, FakeTransaccionesRepository([fila_transaccion()], instituciones=instituciones))

    response = get(client, **params)

    assert response.status_code == 200
    assert response.json()["data"] == []
    assert response.json()["meta"] == {"limit": 100, "count": 0, "total": 0, "next_cursor": None, "anio": 2025}
    assert repo.pedidos == []


def test_result_filters_reach_the_repository(client: TestClient, fake: FakeTransaccionesRepository) -> None:
    get(
        client,
        nivel_institucion="nivel_central",
        canal="telefonico",
        vigencia_canal="no_vigente",
        id_estado_transaccion=2,
    )

    filtros = fake.pedidos[0].consulta.filtros
    assert (filtros.canal, filtros.vigencia_canal, filtros.id_estado_transaccion) == ("telefonico", "no_vigente", 2)


@pytest.mark.parametrize("params", [{}, {"canal": "digital"}, {"id_estado_transaccion": 4}])
def test_without_record_institution_or_level_is_400(
    client: TestClient, fake: FakeTransaccionesRepository, params: dict[str, Any]
) -> None:
    response = get(client, **params)

    assert response.status_code == 400
    assert response.json()["errors"][0]["parameter"] == "nivel_institucion"
    assert fake.pedidos == []


@pytest.mark.parametrize("anio", [2023, ANIO_ACTUAL + 1])
def test_year_outside_published_range_is_400(client: TestClient, fake: FakeTransaccionesRepository, anio: int) -> None:
    response = client.get(URL, params={"anio": anio, "nivel_institucion": "nivel_central"})

    assert response.status_code == 400
    assert response.json()["errors"][0]["parameter"] == "anio"


@pytest.mark.parametrize("params", [{}, {"anio": "1999"}, {"anio": "2101"}, {"anio": "abc"}])
def test_missing_or_invalid_year_is_422(client: TestClient, fake: FakeTransaccionesRepository, params: Any) -> None:
    assert client.get(URL, params={"nivel_institucion": "nivel_central", **params}).status_code == 422


@pytest.mark.parametrize(
    "params",
    [
        # Filtros que ya no existen
        {"tipo_institucion": "Nivel central"},
        {"nombre_institucion": "x"},
        {"nombre": "x"},
        {"estado": "Pendiente"},
        # Nombres de la función o valores inválidos
        {"id_registro": "1"},
        {"codigo_registro": "x"},
        {"validado_autoridad": "Sí"},
        {"nivel_institucion": "Nivel central"},
        {"canal": "Canal digital"},
        {"vigencia_canal": "Vigente"},
        {"id_estado_transaccion": "5"},
        {"id_estado_transaccion": "0"},
        {"id_institucion": "0"},
        {"sort": "estado"},
    ],
)
def test_removed_or_invalid_params_are_422(
    client: TestClient, fake: FakeTransaccionesRepository, params: dict[str, str]
) -> None:
    assert get(client, **{"nivel_institucion": "nivel_central", **params}).status_code == 422


def test_response_has_the_shape_of_the_function(client: TestClient, fake: FakeTransaccionesRepository) -> None:
    body = get(client, nivel_institucion="nivel_central").json()
    fila = body["data"][0]

    assert list(fila) == CAMPOS
    assert fila["institucion"] == INSTITUCION
    assert fila["meses"][0] == {"mes": "enero", "cantidad": 10}
    assert [m["mes"] for m in fila["meses"]][-1] == "diciembre"
    assert len(fila["meses"]) == 12
    assert fila["total"] == 120
    assert fila["estado_transaccion"] == {"id": 4, "estado": "Informa transacciones"}
    assert body["meta"]["anio"] == 2025


def test_null_total_and_months(client: TestClient, app: FastAPI) -> None:
    meses = [{"mes": m["mes"], "cantidad": None} for m in fila_transaccion()["meses"]]
    usar(app, FakeTransaccionesRepository([fila_transaccion(total=None, meses=meses)]))

    fila = get(client, id=6).json()["data"][0]

    assert fila["total"] is None
    assert {m["cantidad"] for m in fila["meses"]} == {None}


def test_total_only_on_first_page_and_cursor_uses_id_and_canal(client: TestClient, app: FastAPI) -> None:
    filas = [fila_transaccion(id=i, canal="digital", total_filas=3) for i in (1, 2, 3)]
    repo = usar(app, FakeTransaccionesRepository(filas))

    primera = get(client, nivel_institucion="nivel_central", limit=2).json()
    segunda = client.get(primera["links"]["next"]).json()

    assert primera["meta"]["total"] == 3
    assert primera["meta"]["count"] == 2
    assert segunda["meta"]["total"] is None
    posicion = repo.pedidos[1].posicion
    assert posicion is not None
    assert posicion.desempate == (2, "digital")


def test_empty_result_has_total_zero(client: TestClient, app: FastAPI) -> None:
    usar(app, FakeTransaccionesRepository([]))

    body = get(client, id=999999).json()

    assert body["data"] == []
    assert body["meta"]["total"] == 0


def test_cursor_of_another_scope_is_400(client: TestClient, app: FastAPI) -> None:
    filas = [fila_transaccion(id=i) for i in (1, 2, 3)]
    usar(app, FakeTransaccionesRepository(filas))
    cursor = get(client, nivel_institucion="nivel_central", limit=1).json()["meta"]["next_cursor"]

    response = get(client, nivel_institucion="municipalidad", limit=1, cursor=cursor)

    assert response.status_code == 400
    assert response.json()["errors"][0]["parameter"] == "cursor"
