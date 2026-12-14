"""Los endpoints de registros con el repositorio reemplazado por un fake."""

import base64
import json
from typing import Any
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from public_api.repositories.registros import RegistrosRepository
from public_api.schemas.common import LARGO_MAX_CURSOR
from public_api.schemas.registros import PREGUNTAS_FILTRABLES, SORT_REGISTROS
from tests.fakes import INSTITUCION, FakeRegistrosRepository, fila_registro

DETALLE = "/api/v1/registros"
POR_CODIGO = "/api/v1/instituciones/codigo/PE-SUP-00604/registros"
POR_ID = "/api/v1/instituciones/id/604/registros"
CAMPOS = [
    "id",
    "codigo",
    "tipo_procedimiento",
    "id_codificador",
    "institucion",
    "nomina",
    "fecha_creacion",
    "fecha_actualizacion",
    "vigencia",
    "fecha_fin_vigencia",
    "estado",
]


def filas_con_nulos() -> list[dict[str, Any]]:
    """Valores repetidos y NULL en las claves de orden, para probar el desempate y los NULL al final."""
    filas = []
    for i in range(1, 12):
        filas.append(
            fila_registro(
                id=i,
                codigo=None if i % 5 == 0 else f"PA-{i % 4:04d}-{i}",
                institucion={**INSTITUCION, "nombre": None if i == 5 else f"Inst {i % 3}"},
                fecha_creacion=None if i in (2, 7) else f"2024-01-0{i % 4 + 1}T10:00:00-03:00",
                fecha_actualizacion=f"2024-02-0{i % 2 + 1}T10:00:00-03:00",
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
    filas = recorrer(client, POR_ID, {"sort": sort, "limit": limit})

    ids = [f["id"] for f in filas]
    esperado = [f["id"] for f in fake.ordenadas(fake.pedidos[0])]
    assert ids == esperado
    assert sorted(ids) == list(range(1, 12))


def test_total_only_on_first_page(client: TestClient, fake: FakeRegistrosRepository) -> None:
    primera = client.get(POR_ID, params={"limit": 5}).json()
    segunda = client.get(primera["links"]["next"]).json()

    assert primera["meta"] == {"limit": 5, "count": 5, "total": 11, "next_cursor": primera["meta"]["next_cursor"]}
    assert segunda["meta"]["total"] is None
    assert len(fake.totales) == 1


def test_links_keep_filters_and_replace_cursor(client: TestClient, fake: FakeRegistrosRepository) -> None:
    primera = client.get(POR_ID, params={"limit": 2, "tipo_id": "TR", "sort": "-codigo"}).json()
    siguiente = primera["links"]["next"]
    tercera_url = client.get(siguiente).json()["links"]["next"]

    assert primera["links"]["self"].startswith(f"{POR_ID}?")
    assert not siguiente.startswith("http")
    query = parse_qs(urlsplit(tercera_url).query)
    assert query["tipo_id"] == ["TR"]
    assert query["sort"] == ["-codigo"]
    assert query["limit"] == ["2"]
    assert len(query["cursor"]) == 1


def test_last_page_has_no_next(client: TestClient, fake: FakeRegistrosRepository) -> None:
    body = client.get(POR_ID, params={"limit": 100}).json()

    assert body["meta"]["next_cursor"] is None
    assert body["links"]["next"] is None


def test_cursor_with_other_filters_is_400(client: TestClient, fake: FakeRegistrosRepository) -> None:
    cursor = client.get(POR_ID, params={"limit": 2}).json()["meta"]["next_cursor"]

    response = client.get(POR_ID, params={"limit": 2, "cursor": cursor, "id_pregunta": 42})

    assert response.status_code == 400
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["errors"][0]["parameter"] == "cursor"


def test_damaged_cursor_is_400(client: TestClient, fake: FakeRegistrosRepository) -> None:
    response = client.get(POR_ID, params={"cursor": "xyz"})

    assert response.status_code == 400
    assert response.json()["code"] == "bad_request"


@pytest.mark.parametrize(
    ("campo", "valor"), [("valor", {"a": 1}), ("valor", ["x"]), ("desempate", [2**70]), ("desempate", [])]
)
def test_altered_cursor_is_400_and_does_not_reach_the_database(
    client: TestClient, fake: FakeRegistrosRepository, campo: str, valor: Any
) -> None:
    """El sort y la huella se copian de un cursor válido; solo cambian los valores."""
    cursor = client.get(POR_ID, params={"limit": 2}).json()["meta"]["next_cursor"]
    datos = json.loads(base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4)))
    datos[campo] = valor
    alterado = base64.urlsafe_b64encode(json.dumps(datos).encode()).decode()

    response = client.get(POR_ID, params={"limit": 2, "cursor": alterado})

    assert response.status_code == 400
    assert response.json()["errors"][0]["parameter"] == "cursor"
    assert len(fake.pedidos) == 1  # solo la primera página llegó al repositorio


def test_record_shape(client: TestClient, app: FastAPI) -> None:
    fila = fila_registro(tipo_procedimiento={"id": "XX", "descripcion": None})
    app.dependency_overrides[RegistrosRepository] = lambda: FakeRegistrosRepository([fila])

    registro = client.get(POR_ID).json()["data"][0]

    assert list(registro) == CAMPOS
    assert "valor_orden" not in registro
    assert registro["institucion"] == INSTITUCION
    assert list(registro["institucion"]) == list(INSTITUCION)
    assert registro["tipo_procedimiento"] == {"id": "XX", "descripcion": None}
    assert registro["nomina"] == fila["nomina"]
    assert registro["fecha_creacion"] == "2023-11-10T15:39:20-03:00"
    assert registro["fecha_actualizacion"] == "2024-12-11T15:58:28-03:00"
    assert registro["fecha_fin_vigencia"] is None
    assert registro["vigencia"] == "vigente"


@pytest.mark.parametrize("url", [POR_ID, POR_CODIGO, f"{DETALLE}/1"])
def test_personal_data_in_nomina_is_masked(client: TestClient, app: FastAPI, url: str) -> None:
    fila = fila_registro()
    respuesta = fila["nomina"]["caracterizacion"][0]
    respuesta["alternativas"] = [{"id_alternativa": None, "alternativa": "Consultas a ana@correo.cl o +56 9 1234 5678"}]
    app.dependency_overrides[RegistrosRepository] = lambda: FakeRegistrosRepository([fila])

    body = client.get(url).json()
    registro = body["data"][0] if isinstance(body["data"], list) else body["data"]

    alternativa = registro["nomina"]["caracterizacion"][0]["alternativas"][0]["alternativa"]
    assert alternativa == "Consultas a ***@******.** o +** * **** ****"


def test_dates_keep_the_offset_of_the_view(client: TestClient, app: FastAPI) -> None:
    """La vista ya trae el offset de Chile (-04:00 en invierno, -03:00 en verano): sale tal cual."""
    fila = fila_registro(
        fecha_creacion="2024-07-01T12:00:00-04:00",
        fecha_actualizacion="2024-01-15T12:00:00-03:00",
        fecha_fin_vigencia="2025-06-30T23:59:59-04:00",
        vigencia="no_vigente",
    )
    app.dependency_overrides[RegistrosRepository] = lambda: FakeRegistrosRepository([fila])

    registro = client.get(POR_ID).json()["data"][0]

    assert registro["fecha_creacion"] == "2024-07-01T12:00:00-04:00"
    assert registro["fecha_actualizacion"] == "2024-01-15T12:00:00-03:00"
    assert registro["fecha_fin_vigencia"] == "2025-06-30T23:59:59-04:00"


def test_tipo_null_keys(client: TestClient, app: FastAPI) -> None:
    fila = fila_registro(tipo_procedimiento={"id": None, "descripcion": None})
    app.dependency_overrides[RegistrosRepository] = lambda: FakeRegistrosRepository([fila])

    assert client.get(POR_ID).json()["data"][0]["tipo_procedimiento"] == {"id": None, "descripcion": None}


def test_filters_reach_the_repository(client: TestClient, fake: FakeRegistrosRepository) -> None:
    response = client.get(
        POR_ID,
        params={
            "id": 6,
            "codigo": "TR-1",
            "tipo_id": "PA",
            "id_pregunta": 42,
            "id_alternativa": 140,
        },
    )

    assert response.status_code == 200
    filtros = fake.pedidos[0].filtros
    assert (filtros.id, filtros.codigo, filtros.tipo_id) == (6, "TR-1", "PA")
    assert (filtros.id_institucion, filtros.codigo_institucion) == (604, None)
    assert (filtros.preguntas, filtros.id_alternativa) == ((42,), 140)


def test_alternative_without_question_searches_every_filterable_question(
    client: TestClient, fake: FakeRegistrosRepository
) -> None:
    client.get(POR_ID, params={"id_alternativa": 140})

    assert fake.pedidos[0].filtros.preguntas == PREGUNTAS_FILTRABLES
    assert len(PREGUNTAS_FILTRABLES) == 27


def test_without_answer_filters_there_is_no_question_filter(client: TestClient, fake: FakeRegistrosRepository) -> None:
    client.get(POR_ID)

    assert fake.pedidos[0].filtros.preguntas is None


@pytest.mark.parametrize(
    "params",
    [
        # Filtros que ya no existen
        {"nombre": "x"},
        {"tipo_descripcion": "Otra Tramitación"},
        {"estado": "Completado"},
        {"vigencia": "vigente"},
        {"usa_notificador_estado": "Sí"},
        {"pago_asociado": "Sí"},
        {"ingreso_solicitudes": "x"},
        # Fuera del contrato o con valores inválidos
        {"validado_autoridad": "Sí"},
        {"page": "2"},
        {"tipo": "PA"},
        {"q": "x"},
        {"tipo_id": "XX"},
        {"nivel_institucion": "Municipalidad"},
        {"id_pregunta": "64"},  # select de integración: no se filtra
        {"id_pregunta": "2"},  # pregunta de texto
        {"id_pregunta": "abc"},
        {"id_alternativa": "0"},
        {"id_institucion": "0"},
        {"id": "abc"},
        {"limit": "500"},
        {"limit": "0"},
        {"sort": "nombre"},
        {"cursor": "x" * (LARGO_MAX_CURSOR + 1)},
        {"codigo": "a\x00b"},
    ],
)
def test_invalid_params_are_422(client: TestClient, fake: FakeRegistrosRepository, params: dict[str, str]) -> None:
    response = client.get(POR_ID, params=params)

    assert response.status_code == 422
    assert response.headers["content-type"] == "application/problem+json"
    assert fake.pedidos == []


def test_detail(client: TestClient, fake: FakeRegistrosRepository) -> None:
    response = client.get(f"{DETALLE}/3")

    assert response.status_code == 200
    assert set(response.json()) == {"data"}
    assert response.json()["data"]["id"] == 3


def test_detail_not_found_is_404(client: TestClient, fake: FakeRegistrosRepository) -> None:
    response = client.get(f"{DETALLE}/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Registro no encontrado"
    assert response.json()["instance"] == "/api/v1/registros/999"


@pytest.mark.parametrize("registro_id", ["abc", "0", "2147483648"])
def test_detail_invalid_id_is_422(client: TestClient, fake: FakeRegistrosRepository, registro_id: str) -> None:
    assert client.get(f"{DETALLE}/{registro_id}").status_code == 422


# --- registros de una institución (por código y por id) ---


def test_institution_by_code_filters_and_accepts_record_filters(
    client: TestClient, fake: FakeRegistrosRepository
) -> None:
    response = client.get(POR_CODIGO, params={"codigo": "PA-0001", "id_pregunta": 42, "sort": "-id", "limit": 2})

    assert response.status_code == 200
    filtros = fake.pedidos[0].filtros
    assert (filtros.codigo_institucion, filtros.id_institucion) == ("PE-SUP-00604", None)
    assert filtros.codigo == "PA-0001"
    assert filtros.preguntas == (42,)
    assert response.json()["links"]["self"].startswith(POR_CODIGO)


def test_institution_by_id_filters_and_accepts_record_filters(
    client: TestClient, fake: FakeRegistrosRepository
) -> None:
    response = client.get(POR_ID, params={"tipo_id": "TR", "id_alternativa": 140, "limit": 2})

    assert response.status_code == 200
    filtros = fake.pedidos[0].filtros
    assert (filtros.codigo_institucion, filtros.id_institucion) == (None, 604)
    assert filtros.tipo_id == "TR"
    assert response.json()["links"]["self"].startswith(POR_ID)


@pytest.mark.parametrize("url", [POR_CODIGO, POR_ID])
def test_institution_walk_with_cursor(client: TestClient, fake: FakeRegistrosRepository, url: str) -> None:
    filas = recorrer(client, url, {"limit": 4})

    assert sorted(f["id"] for f in filas) == list(range(1, 12))


@pytest.mark.parametrize(
    "url", ["/api/v1/instituciones/codigo/NO-EXISTE/registros", "/api/v1/instituciones/id/9/registros"]
)
def test_institution_without_records_is_empty_200(client: TestClient, app: FastAPI, url: str) -> None:
    app.dependency_overrides[RegistrosRepository] = lambda: FakeRegistrosRepository([])

    body = client.get(url).json()

    assert body["data"] == []
    assert body["meta"]["total"] == 0


@pytest.mark.parametrize("codigo", ["con espacio", "a" * 51, "x;drop"])
def test_institution_code_format_is_422(client: TestClient, fake: FakeRegistrosRepository, codigo: str) -> None:
    assert client.get(f"/api/v1/instituciones/codigo/{codigo}/registros").status_code == 422


@pytest.mark.parametrize("id_institucion", ["0", "abc", "2147483648", "-1"])
def test_institution_id_format_is_422(client: TestClient, fake: FakeRegistrosRepository, id_institucion: str) -> None:
    assert client.get(f"/api/v1/instituciones/id/{id_institucion}/registros").status_code == 422


@pytest.mark.parametrize("url", [POR_CODIGO, POR_ID])
@pytest.mark.parametrize(
    "params", [{"codigo_institucion": "X"}, {"id_institucion": "1"}, {"nivel_institucion": "municipalidad"}]
)
def test_institution_filters_in_query_are_422(
    client: TestClient, fake: FakeRegistrosRepository, url: str, params: dict[str, str]
) -> None:
    response = client.get(url, params=params)

    assert response.status_code == 422
    assert fake.pedidos == []


def test_listings_declare_the_expected_query_params(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]

    def query_params(path: str) -> list[str]:
        return [p["name"] for p in paths[path]["get"]["parameters"] if p.get("in") == "query"]

    de_institucion = query_params("/api/v1/instituciones/codigo/{codigo_institucion}/registros")
    assert de_institucion == query_params("/api/v1/instituciones/id/{id_institucion}/registros")
    filtros = {"id", "codigo", "tipo_id", "id_pregunta", "id_alternativa"}
    assert set(de_institucion) == filtros | {"limit", "cursor", "sort"}
    assert "/api/v1/registros" not in paths


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/registros",  # el listado de todos los registros se eliminó: se pide por institución
        "/api/v1/registros/instituciones/X",
        "/v1/registros",
        # El prefijo anterior: todas las rutas de datos cuelgan de /api/v1
        "/cpat/v1/registros/1",
        "/cpat/v1/instituciones/id/604/registros",
        "/cpat/v1/transacciones",
        "/api/v1/transacciones",  # las transacciones se piden por institución
        "/cpat/v1/preguntas-respuestas",
        "/api/v1/preguntas",
        # /api/v1/instituciones/X ya no es 404: es el detalle de una institución con un id inválido (422).
        "/api/v1/instituciones/id/604",
    ],
)
def test_routes_outside_the_contract_are_404(client: TestClient, path: str) -> None:
    assert client.get(path).status_code == 404
