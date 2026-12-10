"""Las transacciones de una institución (por id o por código) con el repositorio reemplazado por un fake."""

import base64
import json
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from public_api.repositories.transacciones import LlamadaFuncion, TransaccionesRepository
from tests.fakes import INSTITUCION, FakeTransaccionesRepository, fila_transaccion

URL = "/api/v1/instituciones/id/604/transacciones"
POR_CODIGO = "/api/v1/instituciones/codigo/{codigo}/transacciones"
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
    "vigencia",
    "estado",
]


def usar(app: FastAPI, repo: FakeTransaccionesRepository) -> FakeTransaccionesRepository:
    app.dependency_overrides[TransaccionesRepository] = lambda: repo
    return repo


@pytest.fixture
def fake(app: FastAPI) -> FakeTransaccionesRepository:
    return usar(app, FakeTransaccionesRepository([fila_transaccion()]))


def get(client: TestClient, url: str = URL, **params: Any) -> Any:
    return client.get(url, params={"anio": 2025, **params})


def por_codigo(codigo: str) -> str:
    return POR_CODIGO.format(codigo=codigo)


def llamada(fake: FakeTransaccionesRepository) -> LlamadaFuncion:
    return fake.pedidos[0].consulta.llamada


def test_by_institution_id_goes_straight_to_the_function(client: TestClient, fake: FakeTransaccionesRepository) -> None:
    assert get(client).status_code == 200

    assert llamada(fake) == LlamadaFuncion(anio=2025, id_institucion=604)
    assert fake.busquedas == []


def test_by_institution_code_looks_up_its_id(client: TestClient, fake: FakeTransaccionesRepository) -> None:
    assert get(client, por_codigo("pe-sup-00604")).status_code == 200

    assert fake.busquedas == ["pe-sup-00604"]
    assert llamada(fake) == LlamadaFuncion(anio=2025, id_institucion=604)


@pytest.mark.parametrize("url", [URL, por_codigo("PE-SUP-00604")])
def test_by_record_goes_to_the_function_with_its_institution(
    client: TestClient, fake: FakeTransaccionesRepository, url: str
) -> None:
    assert get(client, url, id=6, codigo="TR-1").status_code == 200

    assert llamada(fake) == LlamadaFuncion(anio=2025, id_institucion=604, id_registro=6, codigo_registro="TR-1")


def test_unknown_institution_code_is_empty_200_without_calling_the_function(client: TestClient, app: FastAPI) -> None:
    repo = usar(app, FakeTransaccionesRepository([fila_transaccion()], instituciones=[]))

    response = get(client, por_codigo("NO-EXISTE"))

    assert response.status_code == 200
    assert response.json()["data"] == []
    assert response.json()["meta"] == {"limit": 100, "count": 0, "total": 0, "next_cursor": None, "anio": 2025}
    assert repo.pedidos == []


def test_result_filters_reach_the_repository(client: TestClient, fake: FakeTransaccionesRepository) -> None:
    get(client, canal="telefonico", vigencia_canal="no_vigente")

    filtros = fake.pedidos[0].consulta.filtros
    assert (filtros.canal, filtros.vigencia_canal) == ("telefonico", "no_vigente")


@pytest.mark.parametrize("anio", [2023, ANIO_ACTUAL + 1])
@pytest.mark.parametrize("url", [URL, por_codigo("PE-SUP-00604")])
def test_year_outside_published_range_is_400(
    client: TestClient, fake: FakeTransaccionesRepository, url: str, anio: int
) -> None:
    response = client.get(url, params={"anio": anio})

    assert response.status_code == 400
    assert response.json()["errors"][0]["parameter"] == "anio"
    assert fake.busquedas == []  # el año se valida antes de buscar la institución


@pytest.mark.parametrize("params", [{}, {"anio": "1999"}, {"anio": "2101"}, {"anio": "abc"}])
def test_missing_or_invalid_year_is_422(client: TestClient, fake: FakeTransaccionesRepository, params: Any) -> None:
    assert client.get(URL, params=params).status_code == 422


@pytest.mark.parametrize(
    "params",
    [
        # Filtros que ya no existen
        {"tipo_institucion": "Nivel central"},
        {"nombre_institucion": "x"},
        {"nombre": "x"},
        {"estado": "Pendiente"},
        {"id_estado_transaccion": "4"},
        {"nivel_institucion": "nivel_central"},
        # La institución va en la ruta, no en la query
        {"id_institucion": "604"},
        {"codigo_institucion": "PE-SUP-00604"},
        # Nombres de la función o valores inválidos
        {"id_registro": "1"},
        {"codigo_registro": "x"},
        {"validado_autoridad": "Sí"},
        {"canal": "Canal digital"},
        {"vigencia_canal": "Vigente"},
        {"sort": "estado"},
    ],
)
def test_removed_or_invalid_params_are_422(
    client: TestClient, fake: FakeTransaccionesRepository, params: dict[str, str]
) -> None:
    assert get(client, **params).status_code == 422


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/instituciones/id/0/transacciones",
        "/api/v1/instituciones/id/2147483648/transacciones",
        "/api/v1/instituciones/id/abc/transacciones",
        "/api/v1/instituciones/codigo/PE%20SUP/transacciones",
        f"/api/v1/instituciones/codigo/{'A' * 51}/transacciones",
    ],
)
def test_invalid_institution_in_path_is_422(client: TestClient, fake: FakeTransaccionesRepository, path: str) -> None:
    assert client.get(path, params={"anio": 2025}).status_code == 422
    assert (fake.pedidos, fake.busquedas) == ([], [])


def test_both_routes_declare_the_expected_query_params(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]

    def query_params(path: str) -> list[str]:
        return [p["name"] for p in paths[path]["get"]["parameters"] if p.get("in") == "query"]

    por_id = query_params("/api/v1/instituciones/id/{id_institucion}/transacciones")
    assert por_id == query_params("/api/v1/instituciones/codigo/{codigo_institucion}/transacciones")
    filtros = {"anio", "id", "codigo", "canal", "vigencia_canal"}
    assert set(por_id) == filtros | {"limit", "cursor", "sort"}
    assert "/api/v1/transacciones" not in paths


def test_response_has_the_shape_of_the_function(client: TestClient, fake: FakeTransaccionesRepository) -> None:
    body = get(client).json()
    fila = body["data"][0]

    assert list(fila) == CAMPOS
    assert fila["institucion"] == INSTITUCION
    assert fila["meses"][0] == {"mes": "enero", "cantidad": 10}
    assert [m["mes"] for m in fila["meses"]][-1] == "diciembre"
    assert len(fila["meses"]) == 12
    assert fila["total"] == 120
    assert fila["vigencia"] == "vigente"
    assert "estado_transaccion" not in fila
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

    primera = get(client, limit=2).json()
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
    cursor = get(client, limit=1).json()["meta"]["next_cursor"]

    response = get(client, "/api/v1/instituciones/id/605/transacciones", limit=1, cursor=cursor)

    assert response.status_code == 400
    assert response.json()["errors"][0]["parameter"] == "cursor"


def test_cursor_with_total_of_another_type_is_400(client: TestClient, app: FastAPI) -> None:
    """Ordenado por `total` (bigint), el valor del cursor tiene que ser entero; el desempate, (id, canal)."""
    filas = [fila_transaccion(id=i, total=i) for i in (1, 2, 3)]
    repo = usar(app, FakeTransaccionesRepository(filas))
    cursor = get(client, limit=1, sort="total").json()["meta"]["next_cursor"]
    datos = json.loads(base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4)))
    datos["valor"] = "1"
    alterado = base64.urlsafe_b64encode(json.dumps(datos).encode()).decode()

    response = get(client, limit=1, sort="total", cursor=alterado)

    assert response.status_code == 400
    assert response.json()["errors"][0]["parameter"] == "cursor"
    assert len(repo.pedidos) == 1


def test_long_order_value_pages_without_errors(client: TestClient, app: FastAPI) -> None:
    """Ordenado por `nombre`, el cursor lleva el nombre completo: uno largo (con tildes, 2 bytes en UTF-8) no puede
    dejar el cursor sobre su propio máximo, ni en la respuesta (500) ni al pedir la página siguiente (422)."""
    nombre = "Solicitud de información ñandú " * 50  # 1500 caracteres
    filas = [fila_transaccion(id=i, nombre=nombre, valor_orden=nombre) for i in (1, 2)]
    usar(app, FakeTransaccionesRepository(filas))

    primera = get(client, limit=1, sort="nombre")
    assert primera.status_code == 200
    assert len(primera.json()["meta"]["next_cursor"]) > 512

    segunda = client.get(primera.json()["links"]["next"])
    assert segunda.status_code == 200
