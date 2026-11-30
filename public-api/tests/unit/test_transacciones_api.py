"""GET /cpat/v1/transacciones con el repositorio reemplazado por un fake."""

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from public_api.repositories.transacciones import TIPO_MUNICIPIOS, TIPO_NIVEL_CENTRAL, TransaccionesRepository
from public_api.schemas.transacciones import CantidadResponse
from tests.fakes import FakeTransaccionesRepository, fila_transaccion

URL = "/cpat/v1/transacciones"
ANIO_ACTUAL = datetime.now(ZoneInfo("America/Santiago")).year
CAMPOS_PUBLICADOS = {
    "anio",
    "institucion",
    "estado",
    "id",
    "codigo",
    "nombre",
    "vigencia_canal",
    "canal",
    "meses",
    "total",
    "estado_transaccion",
}


def usar(app: FastAPI, repo: FakeTransaccionesRepository) -> FakeTransaccionesRepository:
    app.dependency_overrides[TransaccionesRepository] = lambda: repo
    return repo


@pytest.fixture
def fake(app: FastAPI) -> FakeTransaccionesRepository:
    return usar(app, FakeTransaccionesRepository([fila_transaccion()]))


def get(client: TestClient, **params: Any) -> Any:
    return client.get(URL, params={"anio": 2025, **params})


@pytest.mark.parametrize(
    ("tipo", "esperado"), [("Nivel central", TIPO_NIVEL_CENTRAL), ("Municipalidad", TIPO_MUNICIPIOS)]
)
def test_nivel_central_and_municipios(
    client: TestClient, fake: FakeTransaccionesRepository, tipo: str, esperado: int
) -> None:
    assert get(client, tipo_institucion=tipo).status_code == 200

    llamada = fake.pedidos[0].consulta.llamada
    assert (llamada.tipo_institucion, llamada.id_institucion, llamada.anio) == (esperado, 0, 2025)
    assert fake.busquedas == []


def test_one_institution_by_code(client: TestClient, fake: FakeTransaccionesRepository) -> None:
    assert get(client, codigo_institucion="PE-AGN-00600", tipo_institucion="Municipalidad").status_code == 200

    llamada = fake.pedidos[0].consulta.llamada
    assert (llamada.tipo_institucion, llamada.id_institucion) == (0, 600)  # tipo_institucion se ignora
    assert fake.busquedas[0].codigo == "PE-AGN-00600"


def test_one_record_keeps_only_its_rows(client: TestClient, app: FastAPI) -> None:
    repo = usar(
        app,
        FakeTransaccionesRepository([fila_transaccion()], registro={"id": 3090, "codigo_institucion": "PE-AGN-00600"}),
    )

    assert get(client, codigo="TR-AGN00600-00026", canal="Canal digital").status_code == 200

    assert repo.busquedas[0].codigo_del_registro == "PE-AGN-00600"
    filtros = repo.pedidos[0].consulta.filtros
    assert filtros.id_registro == 3090
    assert filtros.canal == "Canal digital"


def test_record_not_found_is_404(client: TestClient, app: FastAPI) -> None:
    usar(app, FakeTransaccionesRepository([], registro=None))

    response = get(client, id=1, codigo="otro")

    assert response.status_code == 404
    assert response.json()["detail"] == "Registro no encontrado"


def test_institution_not_found_is_404(client: TestClient, app: FastAPI) -> None:
    usar(app, FakeTransaccionesRepository([], instituciones=[]))

    assert get(client, codigo_institucion="NO-EXISTE").status_code == 404


def test_repeated_institution_name_is_400(client: TestClient, app: FastAPI) -> None:
    usar(app, FakeTransaccionesRepository([], instituciones=[{"id": 1, "codigo": "A"}, {"id": 2, "codigo": "B"}]))

    response = get(client, nombre_institucion="Municipalidad")

    assert response.status_code == 400
    assert response.json()["errors"][0]["parameter"] == "nombre_institucion"


@pytest.mark.parametrize("params", [{}, {"nombre": "Postulación"}, {"estado": "Pendiente"}])
def test_without_institution_record_or_type_is_400(
    client: TestClient, fake: FakeTransaccionesRepository, params: dict[str, str]
) -> None:
    response = get(client, **params)

    assert response.status_code == 400
    assert response.json()["errors"][0]["parameter"] == "tipo_institucion"
    assert fake.pedidos == []


@pytest.mark.parametrize("anio", [2023, ANIO_ACTUAL + 1])
def test_year_outside_published_range_is_400(client: TestClient, fake: FakeTransaccionesRepository, anio: int) -> None:
    response = client.get(URL, params={"anio": anio, "tipo_institucion": "Nivel central"})

    assert response.status_code == 400
    assert response.json()["errors"][0]["parameter"] == "anio"


@pytest.mark.parametrize("params", [{}, {"anio": "1999"}, {"anio": "2101"}, {"anio": "abc"}])
def test_missing_or_invalid_year_is_422(client: TestClient, fake: FakeTransaccionesRepository, params: Any) -> None:
    assert client.get(URL, params={"tipo_institucion": "Nivel central", **params}).status_code == 422


@pytest.mark.parametrize(
    "oculto",
    ["id_registro", "codigo_registro", "nombre_registro", "estado_registro", "validado_autoridad", "sigla"],
)
def test_function_names_and_hidden_fields_are_422(
    client: TestClient, fake: FakeTransaccionesRepository, oculto: str
) -> None:
    assert get(client, tipo_institucion="Nivel central", **{oculto: "x"}).status_code == 422


def test_response_has_exactly_the_published_fields(client: TestClient, fake: FakeTransaccionesRepository) -> None:
    fila = get(client, tipo_institucion="Nivel central").json()["data"][0]

    assert set(fila) == CAMPOS_PUBLICADOS
    assert set(fila["institucion"]) == {"codigo", "nombre", "nivel", "ministerio", "codigo_ministerio"}
    assert fila["anio"] == 2025
    assert fila["meses"][0] == {"mes": "enero", "cantidad": 10, "sin_informacion": False}
    assert [m["mes"] for m in fila["meses"]][-1] == "diciembre"
    assert len(fila["meses"]) == 12
    assert fila["total"] == {"cantidad": 120, "sin_informacion": False}


def test_total_only_on_first_page_and_cursor_uses_id_and_canal(client: TestClient, app: FastAPI) -> None:
    filas = [fila_transaccion(id=i, canal="Canal digital", total_filas=3) for i in (1, 2, 3)]
    repo = usar(app, FakeTransaccionesRepository(filas))

    primera = get(client, tipo_institucion="Nivel central", limit=2).json()
    segunda = client.get(primera["links"]["next"]).json()

    assert primera["meta"]["total"] == 3
    assert primera["meta"]["count"] == 2
    assert segunda["meta"]["total"] is None
    posicion = repo.pedidos[1].posicion
    assert posicion is not None
    assert posicion.desempate == (2, "Canal digital")


def test_empty_result_has_total_zero(client: TestClient, app: FastAPI) -> None:
    usar(app, FakeTransaccionesRepository([]))

    body = get(client, tipo_institucion="Municipalidad").json()

    assert body["data"] == []
    assert body["meta"]["total"] == 0


def test_cursor_of_another_form_is_400(client: TestClient, app: FastAPI) -> None:
    filas = [fila_transaccion(id=i) for i in (1, 2, 3)]
    usar(app, FakeTransaccionesRepository(filas))
    cursor = get(client, tipo_institucion="Nivel central", limit=1).json()["meta"]["next_cursor"]

    response = get(client, tipo_institucion="Municipalidad", limit=1, cursor=cursor)

    assert response.status_code == 400
    assert response.json()["errors"][0]["parameter"] == "cursor"


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        ("42", (42, False)),
        ("0", (0, False)),
        ("Sin información", (None, True)),
        (None, (None, False)),
    ],
)
def test_cantidad_from_db(valor: str | None, esperado: tuple[int | None, bool]) -> None:
    cantidad = CantidadResponse.from_db(valor)

    assert (cantidad.cantidad, cantidad.sin_informacion) == esperado


@pytest.mark.parametrize("valor", ["-1", "1.5", "N/A", ""])
def test_cantidad_from_db_rejects_unexpected_values(valor: str) -> None:
    with pytest.raises(ValueError, match="inesperado"):
        CantidadResponse.from_db(valor)
