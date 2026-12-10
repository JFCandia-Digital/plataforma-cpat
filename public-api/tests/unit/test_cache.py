"""Caché condicional: ETag débil, Last-Modified, 304 sin consultar los datos y Cache-Control por recurso."""

from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from public_api.main import create_app
from public_api.repositories.preguntas_respuestas import PreguntasRespuestasRepository, build_validador_query
from public_api.repositories.registros import (
    RegistrosRepository,
    build_validador_listado_query,
    build_validador_registro_query,
)
from public_api.repositories.transacciones import TransaccionesRepository
from public_api.repositories.transacciones import build_validador_query as build_validador_tx_query
from public_api.services.cache import Condiciones, calcular_etag, leer_fecha_http, sin_cambios, ultima_modificacion
from tests.conftest import make_settings
from tests.fakes import (
    LAST_MODIFIED,
    FakePreguntasRepository,
    FakeRegistrosRepository,
    FakeTransaccionesRepository,
    fila_pregunta,
    fila_registro,
    fila_transaccion,
)

SANTIAGO = ZoneInfo("America/Santiago")
PREGUNTAS = "/api/v1/preguntas-respuestas"
REGISTROS = "/api/v1/instituciones/codigo/PE-AGN-00600/registros"
DETALLE = "/api/v1/registros"
TRANSACCIONES = "/api/v1/instituciones/id/604/transacciones"
TX_POR_CODIGO = "/api/v1/instituciones/codigo/PE-SUP-00604/transacciones"
TX_PARAMS = {"anio": 2025}


@pytest.fixture
def preguntas(app: FastAPI) -> FakePreguntasRepository:
    fake = FakePreguntasRepository([fila_pregunta()])
    app.dependency_overrides[PreguntasRespuestasRepository] = lambda: fake
    return fake


@pytest.fixture
def registros(app: FastAPI) -> FakeRegistrosRepository:
    fake = FakeRegistrosRepository([fila_registro(id=1), fila_registro(id=2)])
    app.dependency_overrides[RegistrosRepository] = lambda: fake
    return fake


@pytest.fixture
def transacciones(app: FastAPI) -> FakeTransaccionesRepository:
    fake = FakeTransaccionesRepository([fila_transaccion()])
    app.dependency_overrides[TransaccionesRepository] = lambda: fake
    return fake


# --- primera respuesta ---


@pytest.mark.usefixtures("preguntas", "registros", "transacciones")
@pytest.mark.parametrize(
    ("url", "params", "max_age"),
    [
        (PREGUNTAS, {}, 86400),
        (REGISTROS, {}, 300),
        (f"{DETALLE}/1", {}, 300),
        ("/api/v1/instituciones/id/600/registros", {}, 300),
        (TRANSACCIONES, TX_PARAMS, 300),
        (TX_POR_CODIGO, TX_PARAMS, 300),
    ],
)
def test_first_response_has_validators(client: TestClient, url: str, params: dict[str, Any], max_age: int) -> None:
    response = client.get(url, params=params)

    assert response.status_code == 200
    assert response.headers["etag"].startswith('W/"')
    assert response.headers["last-modified"].endswith(" GMT")
    assert response.headers["cache-control"] == f"public, max-age={max_age}"


def test_max_age_comes_from_settings() -> None:
    app = create_app(make_settings(cache_max_age_preguntas_s=60))
    app.dependency_overrides[PreguntasRespuestasRepository] = lambda: FakePreguntasRepository([])

    assert TestClient(app).get(PREGUNTAS).headers["cache-control"] == "public, max-age=60"


def test_last_modified_is_local_time_sent_in_gmt(client: TestClient, preguntas: FakePreguntasRepository) -> None:
    assert client.get(PREGUNTAS).headers["last-modified"] == LAST_MODIFIED


# --- 304 ---


def test_same_etag_is_304_without_data_query(client: TestClient, preguntas: FakePreguntasRepository) -> None:
    etag = client.get(PREGUNTAS).headers["etag"]

    response = client.get(PREGUNTAS, headers={"If-None-Match": etag})

    assert response.status_code == 304
    assert response.content == b""
    assert response.headers["etag"] == etag
    assert response.headers["last-modified"] == LAST_MODIFIED
    assert response.headers["cache-control"] == "public, max-age=86400"
    assert response.headers["x-request-id"]
    assert (preguntas.validaciones, preguntas.consultas) == (2, 1)  # el 304 corrió el validador, no la consulta


def test_changed_validator_is_200(client: TestClient, preguntas: FakePreguntasRepository) -> None:
    etag = client.get(PREGUNTAS).headers["etag"]
    preguntas.huella = "md5-2"  # alguien editó una pregunta

    response = client.get(PREGUNTAS, headers={"If-None-Match": etag})

    assert response.status_code == 200
    assert response.headers["etag"] != etag


@pytest.mark.parametrize("valor", ["*", 'W/"otro", {etag}', "{sin_w}"])
def test_if_none_match_forms(client: TestClient, preguntas: FakePreguntasRepository, valor: str) -> None:
    etag = client.get(PREGUNTAS).headers["etag"]
    header = valor.format(etag=etag, sin_w=etag.removeprefix("W/"))

    assert client.get(PREGUNTAS, headers={"If-None-Match": header}).status_code == 304


@pytest.mark.parametrize(("desde", "esperado"), [(LAST_MODIFIED, 304), ("Mon, 16 Nov 2026 14:35:02 GMT", 200)])
def test_if_modified_since(client: TestClient, preguntas: FakePreguntasRepository, desde: str, esperado: int) -> None:
    assert client.get(PREGUNTAS, headers={"If-Modified-Since": desde}).status_code == esperado


def test_later_if_modified_since_is_304(client: TestClient, preguntas: FakePreguntasRepository) -> None:
    despues = "Tue, 17 Nov 2026 10:00:00 GMT"

    response = client.get(PREGUNTAS, headers={"If-Modified-Since": despues})

    assert response.status_code == 304
    assert preguntas.consultas == 0


def test_if_none_match_wins_over_if_modified_since(client: TestClient, preguntas: FakePreguntasRepository) -> None:
    headers = {"If-None-Match": 'W/"otro"', "If-Modified-Since": "Tue, 17 Nov 2026 10:00:00 GMT"}

    assert client.get(PREGUNTAS, headers=headers).status_code == 200


@pytest.mark.usefixtures("preguntas")
@pytest.mark.parametrize("desde", ["ayer", "", format_datetime(datetime.now(UTC) + timedelta(days=1), usegmt=True)])
def test_invalid_or_future_if_modified_since_is_ignored(client: TestClient, desde: str) -> None:
    assert client.get(PREGUNTAS, headers={"If-Modified-Since": desde}).status_code == 200


# --- qué cambia el ETag ---


def test_etag_depends_on_parameters(client: TestClient, registros: FakeRegistrosRepository) -> None:
    sin_filtro = client.get(REGISTROS).headers["etag"]
    con_filtro = client.get(REGISTROS, params={"tipo_id": "PA"}).headers["etag"]
    otra_pagina = client.get(REGISTROS, params={"limit": 1}).json()["meta"]["next_cursor"]
    con_cursor = client.get(REGISTROS, params={"limit": 1, "cursor": otra_pagina}).headers["etag"]
    de_otra_institucion = client.get("/api/v1/instituciones/codigo/PE-AGN-00601/registros").headers["etag"]
    por_id = client.get("/api/v1/instituciones/id/600/registros").headers["etag"]
    por_otro_id = client.get("/api/v1/instituciones/id/601/registros").headers["etag"]

    etags = [sin_filtro, con_filtro, con_cursor, de_otra_institucion, por_id, por_otro_id]
    assert len(set(etags)) == 6


def test_registros_etag_changes_when_one_stops_being_published(
    client: TestClient, registros: FakeRegistrosRepository
) -> None:
    etag = client.get(REGISTROS).headers["etag"]
    registros.cantidad -= 1  # mismo max(fecha), un registro menos

    assert client.get(REGISTROS, headers={"If-None-Match": etag}).status_code == 200


@pytest.mark.parametrize("url", [REGISTROS, f"{DETALLE}/1"])
def test_registros_etag_changes_when_form_texts_change(
    client: TestClient, registros: FakeRegistrosRepository, url: str
) -> None:
    """`nomina` trae el texto de preguntas y alternativas: corregirlo en una migración no mueve ninguna fecha."""
    etag = client.get(url).headers["etag"]
    registros.textos = "md5-con-un-texto-corregido"

    assert client.get(url, headers={"If-None-Match": etag}).status_code == 200


@pytest.mark.parametrize("url", [REGISTROS, f"{DETALLE}/1"])
def test_registros_ignore_if_modified_since_but_keep_last_modified(
    client: TestClient, registros: FakeRegistrosRepository, url: str
) -> None:
    """Dejar de publicar un registro o corregir un texto no mueve la fecha: If-Modified-Since daría 304 viejos."""
    primera = client.get(url)

    segunda = client.get(url, headers={"If-Modified-Since": primera.headers["last-modified"]})

    assert segunda.status_code == 200
    assert segunda.headers["last-modified"] == primera.headers["last-modified"]
    assert client.get(url, headers={"If-None-Match": primera.headers["etag"]}).status_code == 304


def test_registros_304_skips_page_and_total(client: TestClient, registros: FakeRegistrosRepository) -> None:
    etag = client.get(REGISTROS).headers["etag"]

    assert client.get(REGISTROS, headers={"If-None-Match": etag}).status_code == 304
    assert (len(registros.pedidos), len(registros.totales)) == (1, 1)


def test_missing_registro_is_404_without_validators(client: TestClient, registros: FakeRegistrosRepository) -> None:
    response = client.get(f"{DETALLE}/999", headers={"If-None-Match": "*"})

    assert response.status_code == 404
    assert "etag" not in response.headers
    assert response.headers["cache-control"] == "no-store"


def test_transacciones_etag_changes_with_period_state(
    client: TestClient, transacciones: FakeTransaccionesRepository
) -> None:
    etag = client.get(TRANSACCIONES, params=TX_PARAMS).headers["etag"]
    transacciones.estados = "md5-otro"  # una institución cerró su período: cambia validado_autoridad

    assert client.get(TRANSACCIONES, params=TX_PARAMS, headers={"If-None-Match": etag}).status_code == 200


def test_transacciones_etag_depends_on_the_institution_in_the_path(
    client: TestClient, transacciones: FakeTransaccionesRepository
) -> None:
    """El validador es del año completo: la institución de la ruta entra al ETag como parámetro."""
    por_id = client.get(TRANSACCIONES, params=TX_PARAMS).headers["etag"]
    por_otro_id = client.get("/api/v1/instituciones/id/605/transacciones", params=TX_PARAMS).headers["etag"]
    por_codigo = client.get(TX_POR_CODIGO, params=TX_PARAMS).headers["etag"]
    por_otro_codigo = client.get("/api/v1/instituciones/codigo/PE-SUP-00605/transacciones", params=TX_PARAMS).headers[
        "etag"
    ]
    con_filtro = client.get(TRANSACCIONES, params={**TX_PARAMS, "canal": "digital"}).headers["etag"]

    assert len({por_id, por_otro_id, por_codigo, por_otro_codigo, con_filtro}) == 5
    otra = client.get("/api/v1/instituciones/id/605/transacciones", params=TX_PARAMS, headers={"If-None-Match": por_id})
    assert otra.status_code == 200


def test_transacciones_304_skips_the_function(client: TestClient, transacciones: FakeTransaccionesRepository) -> None:
    etag = client.get(TRANSACCIONES, params=TX_PARAMS).headers["etag"]

    response = client.get(TRANSACCIONES, params=TX_PARAMS, headers={"If-None-Match": etag})

    assert response.status_code == 304
    assert len(transacciones.pedidos) == 1
    assert transacciones.validaciones == [2025, 2025]


def test_transacciones_invalid_year_is_400_not_304(
    client: TestClient, transacciones: FakeTransaccionesRepository
) -> None:
    response = client.get(TRANSACCIONES, params={**TX_PARAMS, "anio": 2001}, headers={"If-None-Match": "*"})

    assert response.status_code == 400
    assert transacciones.validaciones == []


def test_cors_exposes_etag() -> None:
    app = create_app(make_settings(cors_allowed_origins="https://datos.gob.cl"))
    app.dependency_overrides[PreguntasRespuestasRepository] = lambda: FakePreguntasRepository([])

    response = TestClient(app).get(PREGUNTAS, headers={"Origin": "https://datos.gob.cl"})

    assert "etag" in response.headers["access-control-expose-headers"].lower()


# --- funciones del service ---


def test_etag_is_weak_and_deterministic() -> None:
    etag = calcular_etag("registros", {"b": 1, "a": None}, [datetime(2026, 1, 1), 3])

    assert etag == calcular_etag("registros", {"a": None, "b": 1}, [datetime(2026, 1, 1), 3])
    assert etag != calcular_etag("registros", {"a": None, "b": 1}, [datetime(2026, 1, 1), 4])
    assert etag.startswith('W/"')
    assert len(etag) == 36


def test_last_modified_takes_latest_date_without_microseconds() -> None:
    fechas = [datetime(2026, 7, 1, 10, 0, 0, 999999), None, datetime(2026, 1, 1)]

    # Julio es invierno en Chile (UTC-4).
    assert ultima_modificacion(fechas, SANTIAGO) == datetime(2026, 7, 1, 14, 0, 0, tzinfo=UTC)
    assert ultima_modificacion([None], SANTIAGO) is None


def test_without_last_modified_if_modified_since_never_matches() -> None:
    assert not sin_cambios(Condiciones(if_modified_since="Tue, 17 Nov 2026 10:00:00 GMT"), 'W/"x"', None)


def test_http_date_parsing() -> None:
    assert leer_fecha_http("Mon, 16 Nov 2026 14:35:03 GMT") == datetime(2026, 11, 16, 14, 35, 3, tzinfo=UTC)
    assert leer_fecha_http("no es fecha") is None


# --- SQL de los validadores ---


def sql(query: Any) -> str:
    return " ".join(str(query.compile(compile_kwargs={"literal_binds": True})).split())


def test_preguntas_validator_sql() -> None:
    texto = sql(build_validador_query())

    assert "md5" in texto
    assert "cpat.alternativas" in texto
    assert "llave_api IS NOT NULL" in texto
    assert "max(cpat.preguntas.fecha_actualizacion)" in texto


def test_registros_validators_sql() -> None:
    listado = sql(build_validador_listado_query())
    detalle = sql(build_validador_registro_query(7))

    assert "count(*)" in listado
    assert "validado_autoridad" not in listado + detalle  # la vista ya trae solo lo publicable
    assert "WHERE" not in listado
    assert "max(cpat.instituciones.updated_at)" in listado
    assert "LEFT OUTER JOIN cpat.instituciones" in detalle
    for texto in (listado, detalle):  # la huella de los textos del formulario que trae `nomina`
        assert "md5" in texto
        assert "cpat.preguntas.pregunta" in texto
        assert "cpat.preguntas.tipo_respuesta_render" in texto
        assert "cpat.alternativas.labels" in texto
    assert "cpat.v_registros.id = 7" in detalle


def test_transacciones_validator_sql() -> None:
    texto = sql(build_validador_tx_query(2025))

    assert texto.count("cpat.transacciones.anio = 2025") == 2  # fecha y count(*) del año
    assert "cpat.periodos_instituciones" in texto
    assert "md5" in texto
    assert "cpat.periodos.fecha_inicio < now()" in texto
    assert "max(cpat.procedimiento_administrativo.fecha_actualizacion)" in texto
