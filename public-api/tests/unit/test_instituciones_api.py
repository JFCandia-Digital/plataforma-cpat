"""Los endpoints de instituciones con el repositorio reemplazado por un fake."""

from typing import Any
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from public_api.repositories.instituciones import InstitucionesRepository
from public_api.schemas.common import LARGO_MAX_CURSOR
from public_api.schemas.instituciones import SORT_INSTITUCIONES
from tests.fakes import FakeInstitucionesRepository, fila_institucion

LISTADO = "/api/v1/instituciones"
CAMPOS = ["id", "codigo", "nombre", "sigla", "nivel", "codigo_ministerio", "ministerio", "vigencia"]


def filas_de_prueba() -> list[dict[str, Any]]:
    """Valores repetidos en `nombre` (para el desempate) y NULL en el ministerio y la sigla."""
    filas = []
    for i in range(1, 12):
        municipal = i % 3 == 0
        filas.append(
            fila_institucion(
                id=i,
                codigo=f"PE-{'MUN' if municipal else 'SER'}-{100 - i:05d}",
                nombre=f"Institución {i % 4}",
                sigla=None if municipal else f"S{i}",
                nivel="municipalidad" if municipal else "nivel_central",
                codigo_ministerio=None if municipal else f"PE-MIN-0000{i % 2}",
                ministerio=None if municipal else f"Ministerio {i % 2}",
                vigencia="no_vigente" if i == 7 else "vigente",
            )
        )
    return filas


@pytest.fixture
def fake(app: FastAPI) -> FakeInstitucionesRepository:
    repo = FakeInstitucionesRepository(filas_de_prueba())
    app.dependency_overrides[InstitucionesRepository] = lambda: repo
    return repo


def recorrer(client: TestClient, params: dict[str, Any]) -> list[dict[str, Any]]:
    """Sigue `links.next` hasta la última página y devuelve todas las filas."""
    body = client.get(LISTADO, params=params).json()
    filas = list(body["data"])
    while body["links"]["next"]:
        assert body["meta"]["count"] == len(body["data"])
        body = client.get(body["links"]["next"]).json()
        assert body["meta"]["total"] is None
        filas.extend(body["data"])
    return filas


@pytest.mark.parametrize("sort", [s for campo in SORT_INSTITUCIONES for s in (campo, f"-{campo}")])
@pytest.mark.parametrize("limit", [1, 2, 3, 100])
def test_walking_all_pages_returns_everything_once_in_order(
    client: TestClient, fake: FakeInstitucionesRepository, sort: str, limit: int
) -> None:
    filas = recorrer(client, {"sort": sort, "limit": limit})

    ids = [f["id"] for f in filas]
    assert ids == [f["id"] for f in fake.ordenadas(fake.pedidos[0])]
    assert sorted(ids) == list(range(1, 12))


def test_default_sort_is_codigo(client: TestClient, fake: FakeInstitucionesRepository) -> None:
    client.get(LISTADO)

    assert (fake.pedidos[0].orden, fake.pedidos[0].descendente) == ("codigo", False)


def test_total_only_on_first_page(client: TestClient, fake: FakeInstitucionesRepository) -> None:
    primera = client.get(LISTADO, params={"limit": 5}).json()
    segunda = client.get(primera["links"]["next"]).json()

    assert primera["meta"] == {"limit": 5, "count": 5, "total": 11, "next_cursor": primera["meta"]["next_cursor"]}
    assert segunda["meta"]["total"] is None
    assert len(fake.totales) == 1


def test_links_keep_filters_and_replace_cursor(client: TestClient, fake: FakeInstitucionesRepository) -> None:
    primera = client.get(LISTADO, params={"limit": 2, "nivel": "nivel_central", "sort": "-nombre"}).json()
    tercera_url = client.get(primera["links"]["next"]).json()["links"]["next"]

    assert primera["links"]["self"].startswith(f"{LISTADO}?")
    query = parse_qs(urlsplit(tercera_url).query)
    assert query["nivel"] == ["nivel_central"]
    assert query["sort"] == ["-nombre"]
    assert len(query["cursor"]) == 1


def test_last_page_has_no_next(client: TestClient, fake: FakeInstitucionesRepository) -> None:
    body = client.get(LISTADO).json()

    assert body["meta"]["next_cursor"] is None
    assert body["links"]["next"] is None


@pytest.mark.parametrize(
    ("params", "esperados"),
    [
        ({"nivel": "municipalidad"}, [3, 6, 9]),
        ({"vigencia": "no_vigente"}, [7]),
        ({"codigo": " pe-ser-00095 "}, [5]),  # sin distinguir mayúsculas ni espacios en los extremos
        ({"codigo_ministerio": "PE-MIN-00001"}, [1, 5, 7, 11]),
        ({"nivel": "nivel_central", "vigencia": "no_vigente"}, [7]),  # combinados (AND)
        ({"codigo": "PE-NOX-00000"}, []),  # sin resultados: 200 con data vacía
    ],
)
def test_filters(
    client: TestClient, fake: FakeInstitucionesRepository, params: dict[str, str], esperados: list[int]
) -> None:
    respuesta = client.get(LISTADO, params={**params, "sort": "id"})

    assert respuesta.status_code == 200
    assert [f["id"] for f in respuesta.json()["data"]] == esperados
    assert respuesta.json()["meta"]["total"] == len(esperados)


def test_filters_reach_the_repository(client: TestClient, fake: FakeInstitucionesRepository) -> None:
    client.get(
        LISTADO,
        params={"codigo": "PE-1", "nivel": "municipalidad", "vigencia": "vigente", "codigo_ministerio": "PE-MIN-2"},
    )

    filtros = fake.pedidos[0].filtros
    assert (filtros.codigo, filtros.nivel, filtros.vigencia, filtros.codigo_ministerio) == (
        "PE-1",
        "municipalidad",
        "vigente",
        "PE-MIN-2",
    )


def test_cursor_with_other_filters_is_400(client: TestClient, fake: FakeInstitucionesRepository) -> None:
    cursor = client.get(LISTADO, params={"limit": 2}).json()["meta"]["next_cursor"]

    response = client.get(LISTADO, params={"limit": 2, "cursor": cursor, "nivel": "municipalidad"})

    assert response.status_code == 400
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["errors"][0]["parameter"] == "cursor"


@pytest.mark.parametrize(
    "params",
    [
        {"q": "Agencia"},  # sin búsqueda por texto
        {"nombre": "Agencia"},
        {"page": "2"},
        {"nivel": "Municipalidad"},
        {"nivel": "central"},
        {"vigencia": "Vigente"},
        {"limit": "101"},
        {"limit": "0"},
        {"sort": "ministerio"},
        {"cursor": "x" * (LARGO_MAX_CURSOR + 1)},
        {"codigo": "a\x00b"},
        {"codigo_ministerio": "x" * 256},
    ],
)
def test_invalid_params_are_422(client: TestClient, fake: FakeInstitucionesRepository, params: dict[str, str]) -> None:
    response = client.get(LISTADO, params=params)

    assert response.status_code == 422
    assert response.headers["content-type"] == "application/problem+json"
    assert fake.pedidos == []


def test_institution_shape(client: TestClient, app: FastAPI) -> None:
    fila = fila_institucion(sigla=None, codigo_ministerio=None, ministerio=None)
    app.dependency_overrides[InstitucionesRepository] = lambda: FakeInstitucionesRepository([fila])

    institucion = client.get(LISTADO).json()["data"][0]

    assert list(institucion) == CAMPOS
    assert "valor_orden" not in institucion
    assert institucion == {campo: fila[campo] for campo in CAMPOS}


# --- detalle ---


def test_detail(client: TestClient, fake: FakeInstitucionesRepository) -> None:
    response = client.get(f"{LISTADO}/3")

    assert response.status_code == 200
    assert set(response.json()) == {"data"}
    assert response.json()["data"]["id"] == 3
    assert list(response.json()["data"]) == CAMPOS


def test_detail_not_found_is_404(client: TestClient, fake: FakeInstitucionesRepository) -> None:
    response = client.get(f"{LISTADO}/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Institución no encontrada"
    assert response.json()["instance"] == "/api/v1/instituciones/999"
    assert "etag" not in response.headers


@pytest.mark.parametrize("id_institucion", ["abc", "X", "0", "2147483648", "id", "codigo", "transacciones"])
def test_detail_invalid_id_is_422(client: TestClient, fake: FakeInstitucionesRepository, id_institucion: str) -> None:
    assert client.get(f"{LISTADO}/{id_institucion}").status_code == 422


def test_routes_of_an_institution_still_work(client: TestClient, fake: FakeInstitucionesRepository) -> None:
    """`/instituciones/{id_institucion}` no le quita rutas a `/instituciones/id/{id_institucion}/registros`."""
    assert client.get(f"{LISTADO}/id/3").status_code == 404
    assert client.get(f"{LISTADO}/3/registros").status_code == 404


# --- caché condicional ---


@pytest.mark.parametrize("url", [LISTADO, f"{LISTADO}/3"])
def test_same_etag_is_304_without_data_query(client: TestClient, fake: FakeInstitucionesRepository, url: str) -> None:
    primera = client.get(url)
    pedidos = len(fake.pedidos)

    segunda = client.get(url, headers={"If-None-Match": primera.headers["etag"]})

    assert primera.headers["cache-control"] == "public, max-age=300"
    assert "last-modified" in primera.headers
    assert segunda.status_code == 304
    assert segunda.content == b""
    assert segunda.headers["etag"] == primera.headers["etag"]
    assert len(fake.pedidos) == pedidos


@pytest.mark.parametrize("url", [LISTADO, f"{LISTADO}/3"])
def test_etag_changes_when_published_data_changes(
    client: TestClient, fake: FakeInstitucionesRepository, url: str
) -> None:
    """Una institución que queda validada no mueve ninguna fecha: la huella sí cambia."""
    antes = client.get(url).headers["etag"]
    fake.huella = "md5-con-una-institucion-mas"

    respuesta = client.get(url, headers={"If-None-Match": antes})

    assert respuesta.status_code == 200
    assert respuesta.headers["etag"] != antes


@pytest.mark.parametrize("url", [LISTADO, f"{LISTADO}/3"])
def test_if_modified_since_is_ignored(client: TestClient, fake: FakeInstitucionesRepository, url: str) -> None:
    last_modified = client.get(url).headers["last-modified"]

    assert client.get(url, headers={"If-Modified-Since": last_modified}).status_code == 200


def test_etag_depends_on_parameters(client: TestClient, fake: FakeInstitucionesRepository) -> None:
    etags = {
        client.get(LISTADO).headers["etag"],
        client.get(LISTADO, params={"nivel": "municipalidad"}).headers["etag"],
        client.get(f"{LISTADO}/3").headers["etag"],
        client.get(f"{LISTADO}/4").headers["etag"],
    }

    assert len(etags) == 4
