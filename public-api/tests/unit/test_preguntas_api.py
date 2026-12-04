"""El endpoint con el repositorio reemplazado por un fake (`app.dependency_overrides`)."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from public_api.repositories.preguntas_respuestas import PreguntasRespuestasRepository
from public_api.schemas.common import TipoRegistro
from tests.fakes import FakePreguntasRepository, fila_pregunta

URL = "/cpat/v1/preguntas-respuestas"


@pytest.fixture
def fake(app: FastAPI) -> FakePreguntasRepository:
    repo = FakePreguntasRepository(
        [
            fila_pregunta(),
            fila_pregunta(
                id_pregunta=16,
                aplicacion="solo_pa",
                descripcion_api=None,
                alternativas=[],
            ),
        ]
    )
    app.dependency_overrides[PreguntasRespuestasRepository] = lambda: repo
    return repo


def test_envelope_without_links(client: TestClient, fake: FakePreguntasRepository) -> None:
    body = client.get(URL).json()

    assert set(body) == {"data", "meta"}
    assert body["meta"] == {"total": 2}
    assert len(body["data"]) == body["meta"]["total"]


def test_question_shape(client: TestClient, fake: FakePreguntasRepository) -> None:
    primera, segunda = client.get(URL).json()["data"]

    assert primera == {
        "id_pregunta": 15,
        "pregunta": "¿Tiene pago asociado?",
        "seccion": "identificacion",
        "descripcion": "Indique si hay pago",
        "tipo_registro": [t.value for t in TipoRegistro],
        "alternativas": [
            {"id_pregunta": 15, "id_alternativa": 61, "alternativa": "Sí", "descripcion": None},
            {"id_pregunta": 15, "id_alternativa": 62, "alternativa": "No", "descripcion": "No hay cobro"},
        ],
    }
    assert segunda["tipo_registro"] == [TipoRegistro.FUNCION_COMUN, TipoRegistro.FUNCION_ESPECIFICA]
    assert segunda["alternativas"] == []
    assert segunda["descripcion"] is None
    assert "aplicacion" not in primera
    assert "secuencia" not in primera
    assert "llave_api" not in primera
    assert "permite_busqueda" not in primera


def test_default_filters(client: TestClient, fake: FakePreguntasRepository) -> None:
    client.get(URL)

    assert fake.filtros is not None
    assert (fake.filtros.orden, fake.filtros.descendente) == ("secuencia", False)
    assert fake.filtros.aplicaciones is None


def test_filters_reach_the_repository(client: TestClient, fake: FakePreguntasRepository) -> None:
    response = client.get(
        URL,
        params={
            "id_pregunta": 15,
            "seccion": "identificacion",
            "tipo_registro": "Otra Tramitación",
            "q": "pago",
            "sort": "-seccion",
        },
    )

    assert response.status_code == 200
    filtros = fake.filtros
    assert filtros is not None
    assert filtros.id_pregunta == 15
    assert filtros.seccion == "identificacion"
    assert filtros.aplicaciones is not None
    assert set(filtros.aplicaciones) == {"solo_tramite", "pa_tramite", ""}
    assert filtros.q == "pago"
    assert (filtros.orden, filtros.descendente) == ("seccion", True)


@pytest.mark.parametrize(
    "params",
    [
        {"aplicacion": "solo_pa"},
        {"limit": "10"},
        {"cursor": "abc"},
        {"page": "2"},
        {"llave_api": "pago_asociado"},
        {"permite_busqueda": "Sí"},
        {"sort": "llave_api"},
        {"tipo_registro": "Otro"},
        {"id_pregunta": "abc"},
        {"id_pregunta": "0"},
        {"sort": "descripcion"},
        {"q": "a\x00b"},
        {"q": "x" * 256},
    ],
)
def test_invalid_params_are_422_problem(
    client: TestClient, fake: FakePreguntasRepository, params: dict[str, str]
) -> None:
    response = client.get(URL, params=params)

    assert response.status_code == 422
    assert response.headers["content-type"] == "application/problem+json"
    body = response.json()
    assert body["code"] == "validation_error"
    assert body["errors"][0]["parameter"] in params
    # Nunca se devuelve el valor que mandó el cliente: solo parámetro y mensaje.
    assert all(set(error) == {"parameter", "message"} for error in body["errors"])
    assert fake.filtros is None
