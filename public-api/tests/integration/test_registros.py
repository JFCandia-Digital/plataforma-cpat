"""Registros contra la base: rutas por institución con sus filtros, orden con desempate, cursor, total, json y 404."""

from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient

from tests.integration.conftest import ids

DETALLE = "/api/v1/registros"
# Fixtures: la institución 600 (nivel central) tiene los registros 101, 102 y 107; la 230 (municipalidad), 103 y 104.
INST_600 = "/api/v1/instituciones/id/600/registros"
INST_230 = "/api/v1/instituciones/id/230/registros"


def test_listing_of_all_records_does_not_exist(client: TestClient) -> None:
    assert client.get("/api/v1/registros").status_code == 404


@pytest.mark.parametrize(("url", "esperados"), [(INST_600, [101, 102, 107]), (INST_230, [103, 104])])
def test_all_rows_of_each_institution(client: TestClient, url: str, esperados: list[int]) -> None:
    respuesta = client.get(url, params={"sort": "id"})

    assert respuesta.status_code == 200
    assert ids(respuesta) == esperados
    assert respuesta.json()["meta"]["total"] == len(esperados)


@pytest.mark.parametrize(
    ("url", "params", "esperados"),
    [
        # Datos del registro
        (INST_600, {"id": "102"}, [102]),
        (INST_230, {"id": "102"}, []),  # el registro es de otra institución
        (INST_600, {"codigo": " tr-agp-00001 "}, [101]),  # sin distinguir mayúsculas ni espacios en los extremos
        (INST_600, {"tipo_id": "PA"}, [102]),
        # Respuestas de nomina.caracterizacion (en cpat.respuestas; el 105 no está en la vista y no sale)
        (INST_600, {"id_pregunta": "42"}, [101, 102]),
        (INST_230, {"id_pregunta": "42"}, [103]),
        (INST_600, {"id_pregunta": "42", "id_alternativa": "140"}, [101]),
        (INST_600, {"id_alternativa": "140"}, [101]),
        (INST_230, {"id_alternativa": "140"}, [103]),
        (INST_600, {"id_alternativa": "61"}, [101]),
        (INST_230, {"id_pregunta": "107"}, [103]),
        (INST_600, {"id_pregunta": "110"}, []),  # se puede filtrar aunque nadie la haya respondido
        (INST_600, {"id_alternativa": "999"}, []),  # alternativa de la pregunta 2 (de texto): no se filtra
        (INST_600, {"id_alternativa": "150"}, []),  # alternativa de notificaciones: no es de caracterización
        # Combinados (AND)
        (INST_600, {"tipo_id": "TR", "id_alternativa": "140"}, [101]),
    ],
)
def test_filters(client: TestClient, url: str, params: dict[str, str], esperados: list[int]) -> None:
    respuesta = client.get(url, params={**params, "sort": "id"})

    assert respuesta.status_code == 200
    assert ids(respuesta) == esperados
    assert respuesta.json()["meta"]["total"] == len(esperados)


@pytest.mark.parametrize(
    "parametro",
    [
        "tipo",
        "nombre",
        "estado",
        "vigencia",
        "pago_asociado",
        "fecha_creacion_desde",
        "q",
        "page",
        # La institución va en la ruta
        "id_institucion",
        "codigo_institucion",
        "nivel_institucion",
    ],
)
def test_parameters_outside_the_list_are_422(client: TestClient, parametro: str) -> None:
    respuesta = client.get(INST_600, params={parametro: "x"})

    assert respuesta.status_code == 422
    assert respuesta.json()["errors"][0]["parameter"] == parametro


@pytest.mark.parametrize(
    "url", ["/api/v1/instituciones/codigo/PE-MUN-00230/registros", "/api/v1/instituciones/id/230/registros"]
)
def test_by_institution(client: TestClient, url: str) -> None:
    assert ids(client.get(url, params={"sort": "id"})) == [103, 104]
    assert ids(client.get(url, params={"sort": "id", "id_pregunta": "107"})) == [103]


@pytest.mark.parametrize(
    "url", ["/api/v1/instituciones/codigo/PE-NOX-00000/registros", "/api/v1/instituciones/id/12345/registros"]
)
def test_unknown_institution_is_empty_200(client: TestClient, url: str) -> None:
    vacia = client.get(url)

    assert vacia.status_code == 200
    assert vacia.json()["data"] == []


def test_by_code_and_by_id_return_the_same(client: TestClient) -> None:
    por_codigo = client.get("/api/v1/instituciones/codigo/PE-AGN-00600/registros").json()
    por_id = client.get("/api/v1/instituciones/id/600/registros").json()

    assert por_codigo["data"] == por_id["data"]
    assert por_codigo["meta"] == por_id["meta"]


@pytest.mark.parametrize(
    ("url", "sort", "esperados"),
    [
        (INST_600, "codigo", [102, 101, 107]),
        (INST_600, "-fecha_creacion", [101, 107, 102]),  # misma fecha en 101 y 107: desempate por id
        (INST_600, "fecha_actualizacion", [107, 102, 101]),
        (INST_600, "nombre_institucion", [101, 102, 107]),  # misma institución: desempate por id
        (INST_230, "-fecha_creacion", [103, 104]),  # 104 sin fecha, al final
        (INST_230, "-codigo", [104, 103]),
    ],
)
def test_order_and_full_cursor_walk(client: TestClient, url: str, sort: str, esperados: list[int]) -> None:
    """Página de a 1 con el cursor: el recorrido completo da el orden esperado, sin repetir ni saltar filas."""
    vistos: list[int] = []
    params: dict[str, Any] = {"sort": sort, "limit": 1}
    primera = True
    while True:
        respuesta = client.get(url, params=params)
        assert respuesta.status_code == 200
        cuerpo = respuesta.json()
        assert (cuerpo["meta"]["total"] == len(esperados)) if primera else (cuerpo["meta"]["total"] is None)
        vistos += ids(respuesta)
        if cuerpo["meta"]["next_cursor"] is None:
            break
        params = {"sort": sort, "limit": 1, "cursor": cuerpo["meta"]["next_cursor"]}
        primera = False

    assert vistos == esperados


def test_total_matches_unpaginated_rows(client: TestClient) -> None:
    pagina = client.get(INST_600, params={"limit": 2}).json()
    todas = client.get(INST_600, params={"limit": 100}).json()

    assert pagina["meta"]["total"] == len(todas["data"]) == 3
    assert pagina["meta"]["count"] == 2


def test_detail_json_identical_to_table(client: TestClient, conexion_admin: psycopg.Connection[Any]) -> None:
    dato = client.get(f"{DETALLE}/101").json()["data"]
    fila = conexion_admin.execute(
        "SELECT tipo_procedimiento, id_codificador, institucion, nomina FROM cpat.v_registros WHERE id = 101"
    ).fetchone()
    assert fila is not None

    tipo, id_codificador, institucion, nomina = fila
    assert dato["tipo_procedimiento"] == tipo
    assert dato["id_codificador"] == id_codificador == 271224
    assert dato["institucion"] == institucion
    assert dato["nomina"] == nomina  # los bloques de interop, con la pregunta 43 repetida, intactos
    assert dato["fecha_creacion"] == "2024-01-10T09:00:00-03:00"


def test_page_row_equals_detail(client: TestClient) -> None:
    en_pagina = next(r for r in client.get(INST_600).json()["data"] if r["id"] == 101)

    assert en_pagina == client.get(f"{DETALLE}/101").json()["data"]


def test_winter_offset_unknown_type_and_end_of_validity(client: TestClient) -> None:
    invierno = client.get(f"{DETALLE}/102").json()["data"]
    desconocido = client.get(f"{DETALLE}/104").json()["data"]

    assert invierno["fecha_creacion"] == "2023-05-01T10:00:00-04:00"
    assert desconocido["tipo_procedimiento"] == {"id": "XX", "descripcion": None}
    assert desconocido["fecha_creacion"] is None
    assert desconocido["vigencia"] == "no_vigente"
    assert desconocido["fecha_fin_vigencia"] == "2024-12-31T23:59:59-03:00"
    assert desconocido["nomina"]["caracterizacion"] == []


@pytest.mark.parametrize("registro_id", [105, 999999])
def test_missing_is_404(client: TestClient, registro_id: int) -> None:
    respuesta = client.get(f"{DETALLE}/{registro_id}")

    assert respuesta.status_code == 404
    assert respuesta.headers["content-type"] == "application/problem+json"


def test_conditional_cache_against_the_database(client: TestClient) -> None:
    primera = client.get(INST_600)

    segunda = client.get(INST_600, headers={"If-None-Match": primera.headers["etag"]})

    assert segunda.status_code == 304
    # max(fecha_actualizacion) de la vista sin el offset: es hora de Chile (verano, UTC-3).
    assert primera.headers["last-modified"] == "Mon, 16 Nov 2026 14:35:03 GMT"


def test_etag_changes_when_a_form_text_changes(client: TestClient, conexion_admin: psycopg.Connection[Any]) -> None:
    """Una migración que corrige el texto de una pregunta no mueve ninguna fecha, pero cambia `nomina`."""
    antes = client.get(INST_600).headers["etag"]
    original = conexion_admin.execute("SELECT pregunta FROM cpat.preguntas WHERE id_pregunta = 11").fetchone()
    assert original is not None
    try:
        conexion_admin.execute("UPDATE cpat.preguntas SET pregunta = pregunta || ' (corregida)' WHERE id_pregunta = 11")

        respuesta = client.get(INST_600, headers={"If-None-Match": antes})
    finally:
        conexion_admin.execute("UPDATE cpat.preguntas SET pregunta = %s WHERE id_pregunta = 11", (original[0],))

    assert respuesta.status_code == 200
    assert respuesta.headers["etag"] != antes
