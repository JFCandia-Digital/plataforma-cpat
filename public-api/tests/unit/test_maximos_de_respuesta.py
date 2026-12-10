"""Los máximos de las respuestas (maxLength, maxItems) se documentan en la spec, pero no se validan al responder.

Si se validaran, un dato más largo que el máximo (un nombre, un texto, una lista de respuestas) convertiría la
página completa en un 500.
"""

from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from public_api.repositories.preguntas_respuestas import PreguntasRespuestasRepository
from public_api.repositories.registros import RegistrosRepository
from public_api.repositories.transacciones import TransaccionesRepository
from public_api.schemas import common, preguntas_respuestas, registros, transacciones
from public_api.schemas.common import ResponseModel
from tests.fakes import (
    FakePreguntasRepository,
    FakeRegistrosRepository,
    FakeTransaccionesRepository,
    fila_pregunta,
    fila_registro,
    fila_transaccion,
)


def test_long_transaction_name_is_200(client: TestClient, app: FastAPI) -> None:
    nombre = "n" * 6000  # la spec documenta 5000
    repo = FakeTransaccionesRepository([fila_transaccion(nombre=nombre)])
    app.dependency_overrides[TransaccionesRepository] = lambda: repo

    response = client.get("/api/v1/instituciones/id/604/transacciones", params={"anio": 2025})

    assert response.status_code == 200
    assert response.json()["data"][0]["nombre"] == nombre


def test_long_text_and_many_answers_in_a_record_are_200(client: TestClient, app: FastAPI) -> None:
    fila = fila_registro()
    respuesta = fila["nomina"]["caracterizacion"][0]
    # La spec documenta 50000 caracteres por alternativa y 100 alternativas por respuesta.
    respuesta["alternativas"] = [{"id_alternativa": None, "alternativa": "t" * 60000}] * 150
    app.dependency_overrides[RegistrosRepository] = lambda: FakeRegistrosRepository([fila])

    response = client.get("/api/v1/registros/1")

    assert response.status_code == 200
    assert len(response.json()["data"]["nomina"]["caracterizacion"][0]["alternativas"]) == 150


def test_long_question_description_is_200(client: TestClient, app: FastAPI) -> None:
    fila = fila_pregunta(descripcion_api="d" * 6000)  # la spec documenta 5000
    app.dependency_overrides[PreguntasRespuestasRepository] = lambda: FakePreguntasRepository([fila])

    response = client.get("/api/v1/preguntas-respuestas")

    assert response.status_code == 200


def restricciones_de_largo(schema: Any, ruta: str = "") -> list[str]:
    """Dónde valida largos el core schema de Pydantic (`max_length` o `min_length`, en texto o en listas)."""
    encontradas: list[str] = []
    if isinstance(schema, dict):
        for llave, valor in schema.items():
            if llave in {"max_length", "min_length"}:
                encontradas.append(f"{ruta}.{llave}")
            encontradas += restricciones_de_largo(valor, f"{ruta}.{llave}")
    elif isinstance(schema, list):
        for i, valor in enumerate(schema):
            encontradas += restricciones_de_largo(valor, f"{ruta}[{i}]")
    return encontradas


def test_response_models_do_not_validate_lengths() -> None:
    """Para documentar un máximo en una respuesta, `LargoDocumentado`; `max_length` es para los parámetros."""
    modulos = [common, preguntas_respuestas, registros, transacciones]
    modelos = {
        valor
        for modulo in modulos
        for valor in vars(modulo).values()
        if isinstance(valor, type) and issubclass(valor, ResponseModel) and valor is not ResponseModel
    }

    errores = {
        modelo.__name__: restricciones
        for modelo in modelos
        if (restricciones := restricciones_de_largo(modelo.__pydantic_core_schema__))
    }

    assert len(modelos) > 10
    assert errores == {}
