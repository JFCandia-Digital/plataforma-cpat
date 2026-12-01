"""Los tres endpoints de registros con el repositorio reemplazado por un fake."""

from typing import Any
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from public_api.repositories.registros import RegistrosRepository
from public_api.schemas.registros import SORT_REGISTROS
from tests.fakes import FakeRegistrosRepository, fila_registro

URL = "/cpat/v1/registros"


def filas_con_nulos() -> list[dict[str, Any]]:
    """Valores repetidos y NULL en las claves de orden, para probar el desempate y los NULL al final."""
    filas = []
    for i in range(1, 12):
        filas.append(
            fila_registro(
                id=i,
                codigo=f"PA-{i % 4:04d}-{i}",
                nombre=None if i % 3 == 0 else f"Nombre {i % 2}",
                institucion={**fila_registro()["institucion"], "nombre": None if i == 5 else f"Inst {i % 3}"},
                fecha_creacion=None if i in (2, 7) else f"2024-01-0{i % 4 + 1} 10:00:00",
                fecha_actualizacion=f"2024-02-0{i % 2 + 1} 10:00:00",
            )
        )
    return filas


@pytest.fixture
def fake(app: FastAPI) -> FakeRegistrosRepository:
    repo = FakeRegistrosRepository(filas_con_nulos())
    app.dependency_overrides[RegistrosRepository] = lambda: repo
    return repo


def recorrer(client: TestClient, url: str, params: dict[str, Any]) -> list[dict[str, Any]]:
    """Sigue `links.next` hasta la última página y devuelve todas las filas."""
    body = client.get(url, params=params).json()
    filas = list(body["data"])
    while body["links"]["next"]:
        assert body["meta"]["count"] == len(body["data"])
        body = client.get(body["links"]["next"]).json()
        assert body["meta"]["total"] is None
        filas.extend(body["data"])
    return filas


@pytest.mark.parametrize("sort", [s for campo in SORT_REGISTROS for s in (campo, f"-{campo}")])
@pytest.mark.parametrize("limit", [1, 2, 3, 100])
def test_walking_all_pages_returns_everything_once_in_order(
    client: TestClient, fake: FakeRegistrosRepository, sort: str, limit: int
) -> None:
    filas = recorrer(client, URL, {"sort": sort, "limit": limit})

    ids = [f["id"] for f in filas]
    esperado = [f["id"] for f in fake.ordenadas(fake.pedidos[0])]
    assert ids == esperado
    assert sorted(ids) == list(range(1, 12))


def test_total_only_on_first_page(client: TestClient, fake: FakeRegistrosRepository) -> None:
    primera = client.get(URL, params={"limit": 5}).json()
    segunda = client.get(primera["links"]["next"]).json()

    assert primera["meta"] == {"limit": 5, "count": 5, "total": 11, "next_cursor": primera["meta"]["next_cursor"]}
    assert segunda["meta"]["total"] is None
    assert len(fake.totales) == 1


def test_links_keep_filters_and_replace_cursor(client: TestClient, fake: FakeRegistrosRepository) -> None:
    primera = client.get(URL, params={"limit": 2, "pago_asociado": "Sí", "sort": "-codigo"}).json()
    siguiente = primera["links"]["next"]
    tercera_url = client.get(siguiente).json()["links"]["next"]

    assert primera["links"]["self"].startswith("/cpat/v1/registros?")
    assert not siguiente.startswith("http")
    query = parse_qs(urlsplit(tercera_url).query)
    assert query["pago_asociado"] == ["Sí"]
    assert query["sort"] == ["-codigo"]
    assert query["limit"] == ["2"]
    assert len(query["cursor"]) == 1


def test_last_page_has_no_next(client: TestClient, fake: FakeRegistrosRepository) -> None:
    body = client.get(URL, params={"limit": 100}).json()

    assert body["meta"]["next_cursor"] is None
    assert body["links"]["next"] is None


def test_cursor_with_other_filters_is_400(client: TestClient, fake: FakeRegistrosRepository) -> None:
    cursor = client.get(URL, params={"limit": 2}).json()["meta"]["next_cursor"]

    response = client.get(URL, params={"limit": 2, "cursor": cursor, "pago_asociado": "Sí"})

    assert response.status_code == 400
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["errors"][0]["parameter"] == "cursor"


def test_damaged_cursor_is_400(client: TestClient, fake: FakeRegistrosRepository) -> None:
    response = client.get(URL, params={"cursor": "xyz"})

    assert response.status_code == 400
    assert response.json()["code"] == "bad_request"


def test_record_shape(client: TestClient, app: FastAPI) -> None:
    fila = fila_registro(tipo_procedimiento={"id": "XX", "descripcion": None})
    app.dependency_overrides[RegistrosRepository] = lambda: FakeRegistrosRepository([fila])

    registro = client.get(URL).json()["data"][0]

    assert "validado_autoridad" not in registro
    assert "valor_orden" not in registro
    assert len(registro) == 49
    assert list(registro)[:4] == ["institucion", "id", "codigo", "nombre"]
    assert registro["institucion"] == fila["institucion"]
    assert registro["tipo_procedimiento"] == {"id": "XX", "descripcion": None}
    # Grupos tal cual, incluida la llave repetida dentro de un elemento
    assert registro["documentos_requeridos"] == fila["documentos_requeridos"]
    assert registro["otras_fuentes_normativas"] == fila["otras_fuentes_normativas"]
    assert registro["etapas_notificacion"] == fila["etapas_notificacion"]
    assert registro["fecha_creacion"] == "2024-10-24T18:07:19-03:00"
    assert registro["fecha_actualizacion"] == "2024-11-07T10:53:20-03:00"
    assert registro["fecha_fin_vigencia"] is None
    assert registro["fecha_digitalizacion"] == "2020"


def test_dates_use_chile_offset_in_winter_and_summer(client: TestClient, app: FastAPI) -> None:
    fila = fila_registro(fecha_creacion="2024-07-01 12:00:00", fecha_actualizacion="2024-01-15 12:00:00")
    app.dependency_overrides[RegistrosRepository] = lambda: FakeRegistrosRepository([fila])

    registro = client.get(URL).json()["data"][0]

    assert registro["fecha_creacion"] == "2024-07-01T12:00:00-04:00"
    assert registro["fecha_actualizacion"] == "2024-01-15T12:00:00-03:00"


def test_tipo_null_keys(client: TestClient, app: FastAPI) -> None:
    fila = fila_registro(tipo_procedimiento={"id": None, "descripcion": None})
    app.dependency_overrides[RegistrosRepository] = lambda: FakeRegistrosRepository([fila])

    assert client.get(URL).json()["data"][0]["tipo_procedimiento"] == {"id": None, "descripcion": None}


def test_filters_reach_the_repository(client: TestClient, fake: FakeRegistrosRepository) -> None:
    response = client.get(
        URL,
        params={"tipo_id": "PA", "tipo_descripcion": "Otra Tramitación", "vigencia": "No Vigente", "estado": "x"},
    )

    assert response.status_code == 200
    filtros = fake.pedidos[0].filtros
    assert filtros.tipo_id == "PA"
    assert filtros.tipo_descripcion == "Otra Tramitación"
    assert filtros.vigencia == "No Vigente"
    assert filtros.estado == "x"
    assert filtros.codigo_institucion is None


@pytest.mark.parametrize(
    "params",
    [
        {"validado_autoridad": "Sí"},
        {"page": "2"},
        {"tipo": "PA"},
        {"q": "x"},
        {"codigo_institucion": "X"},
        {"segmento_usuarios": "x"},
        {"tipo_id": "XX"},
        {"tipo_descripcion": "Otro"},
        {"vigencia": "vigente"},
        {"id": "abc"},
        {"limit": "500"},
        {"limit": "0"},
        {"sort": "descripcion"},
        {"cursor": "x" * 513},
        {"codigo": "a\x00b"},
    ],
)
def test_invalid_params_are_422(client: TestClient, fake: FakeRegistrosRepository, params: dict[str, str]) -> None:
    response = client.get(URL, params=params)

    assert response.status_code == 422
    assert response.headers["content-type"] == "application/problem+json"
    assert fake.pedidos == []


def test_detail(client: TestClient, fake: FakeRegistrosRepository) -> None:
    response = client.get(f"{URL}/3")

    assert response.status_code == 200
    assert set(response.json()) == {"data"}
    assert response.json()["data"]["id"] == 3


def test_detail_not_found_is_404(client: TestClient, fake: FakeRegistrosRepository) -> None:
    response = client.get(f"{URL}/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Registro no encontrado"
    assert response.json()["instance"] == "/cpat/v1/registros/999"


@pytest.mark.parametrize("registro_id", ["abc", "0", "2147483648"])
def test_detail_invalid_id_is_422(client: TestClient, fake: FakeRegistrosRepository, registro_id: str) -> None:
    assert client.get(f"{URL}/{registro_id}").status_code == 422


def test_institution_filters_and_accepts_the_same_params(client: TestClient, fake: FakeRegistrosRepository) -> None:
    url = "/cpat/v1/instituciones/PE-MUN-00230/registros"
    response = client.get(url, params={"codigo": "PA-0001", "pago_asociado": "Sí", "sort": "-id", "limit": 2})

    assert response.status_code == 200
    filtros = fake.pedidos[0].filtros
    assert filtros.codigo_institucion == "PE-MUN-00230"
    assert filtros.codigo == "PA-0001"
    assert response.json()["links"]["self"].startswith(url)


def test_institution_walk_with_cursor(client: TestClient, fake: FakeRegistrosRepository) -> None:
    filas = recorrer(client, "/cpat/v1/instituciones/PE-MUN-00230/registros", {"limit": 4})

    assert sorted(f["id"] for f in filas) == list(range(1, 12))


def test_institution_without_records_is_empty_200(client: TestClient, app: FastAPI) -> None:
    app.dependency_overrides[RegistrosRepository] = lambda: FakeRegistrosRepository([])

    body = client.get("/cpat/v1/instituciones/NO-EXISTE/registros").json()

    assert body["data"] == []
    assert body["meta"]["total"] == 0


@pytest.mark.parametrize("codigo", ["con espacio", "a" * 51, "x;drop"])
def test_institution_code_format_is_422(client: TestClient, fake: FakeRegistrosRepository, codigo: str) -> None:
    assert client.get(f"/cpat/v1/instituciones/{codigo}/registros").status_code == 422


def test_institution_code_in_query_is_422(client: TestClient, fake: FakeRegistrosRepository) -> None:
    response = client.get("/cpat/v1/instituciones/PE-MUN-00230/registros", params={"codigo_institucion": "X"})

    assert response.status_code == 422


def test_both_listings_declare_the_same_query_params(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]

    def query_params(path: str) -> list[str]:
        return [p["name"] for p in paths[path]["get"]["parameters"] if p.get("in") == "query"]

    assert query_params("/cpat/v1/registros") == query_params("/cpat/v1/instituciones/{codigo_institucion}/registros")
    assert len(query_params("/cpat/v1/registros")) == 19 + 3


@pytest.mark.parametrize(
    "path", ["/cpat/v1/registros/instituciones/X", "/v1/registros", "/cpat/v1/preguntas", "/cpat/v1/instituciones/X"]
)
def test_routes_outside_the_contract_are_404(client: TestClient, path: str) -> None:
    assert client.get(path).status_code == 404
