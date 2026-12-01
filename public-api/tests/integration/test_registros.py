"""Registros contra la base: los 19 filtros, orden con desempate, cursor, total, jsonb y 404."""

from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient

from tests.integration.conftest import ids

URL = "/cpat/v1/registros"
PUBLICADOS = [101, 102, 103, 104, 107]  # 105 sin validar y 106 sin código no salen


def test_only_published_rows(client: TestClient) -> None:
    respuesta = client.get(URL, params={"sort": "id"})

    assert respuesta.status_code == 200
    assert ids(respuesta) == PUBLICADOS
    assert respuesta.json()["meta"]["total"] == 5


@pytest.mark.parametrize(
    ("filtro", "valor", "esperados"),
    [
        # Los 8 fijos
        ("id", "102", [102]),
        ("codigo", " tr-agp-00001 ", [101]),  # sin distinguir mayúsculas ni espacios en los extremos
        ("nombre", "PERMISO DE PRUEBA", [101, 107]),
        ("tipo_id", "PA", [102]),
        ("tipo_descripcion", "Otra Tramitación", [101, 107]),
        ("estado", "pendiente", [102]),
        ("vigencia", "No Vigente", [104]),
        ("usa_notificador_estado", "Sí", [101]),
        # Las 11 respuestas del formulario
        ("requiere_otras_fuentes", "Sí", [101, 103]),
        ("pago_asociado", "No", [102]),
        ("tipo_usuario", "Empresas", [102]),
        ("nivel_digitalizacion", "Mixto", [103]),
        ("tipo_expediente", "Electrónico", [101]),
        ("interesados_acceden_expediente", "No", [102]),
        ("firma_electronica", "Avanzada", [101]),
        ("practica_notificaciones", "No", [102]),
        ("requiere_documentos", "Sí", [101, 103]),
        ("medio_comunicaciones_oficiales", "Carta", [102]),
        ("ingreso_solicitudes", "Presencial", [102]),
    ],
)
def test_each_filter(client: TestClient, filtro: str, valor: str, esperados: list[int]) -> None:
    respuesta = client.get(URL, params={filtro: valor, "sort": "id"})

    assert respuesta.status_code == 200
    assert ids(respuesta) == esperados
    assert respuesta.json()["meta"]["total"] == len(esperados)


@pytest.mark.parametrize(
    "parametro", ["tipo", "codigo_institucion", "fecha_creacion_desde", "q", "segmento_usuarios", "page"]
)
def test_parameters_outside_the_list_are_422(client: TestClient, parametro: str) -> None:
    respuesta = client.get(URL, params={parametro: "x"})

    assert respuesta.status_code == 422
    assert respuesta.json()["errors"][0]["parameter"] == parametro


def test_by_institution(client: TestClient) -> None:
    assert ids(client.get("/cpat/v1/instituciones/PE-MUN-00230/registros", params={"sort": "id"})) == [103, 104]
    vacia = client.get("/cpat/v1/instituciones/PE-NOX-00000/registros")
    assert vacia.status_code == 200
    assert vacia.json()["data"] == []


@pytest.mark.parametrize(
    ("sort", "esperados"),
    [
        ("codigo", [102, 103, 101, 107, 104]),
        ("nombre", [102, 103, 101, 107, 104]),  # 101 y 107 se llaman igual: desempate por id
        ("-fecha_creacion", [103, 101, 107, 102, 104]),  # misma fecha en 101 y 107; 104 sin fecha, al final
        ("fecha_actualizacion", [107, 104, 102, 103, 101]),
        ("nombre_institucion", [101, 102, 107, 103, 104]),
    ],
)
def test_order_and_full_cursor_walk(client: TestClient, sort: str, esperados: list[int]) -> None:
    """Página de a 1 con el cursor: el recorrido completo da el orden esperado, sin repetir ni saltar filas."""
    vistos: list[int] = []
    params: dict[str, Any] = {"sort": sort, "limit": 1}
    primera = True
    while True:
        respuesta = client.get(URL, params=params)
        assert respuesta.status_code == 200
        cuerpo = respuesta.json()
        assert (cuerpo["meta"]["total"] == 5) if primera else (cuerpo["meta"]["total"] is None)
        vistos += ids(respuesta)
        if cuerpo["meta"]["next_cursor"] is None:
            break
        params = {"sort": sort, "limit": 1, "cursor": cuerpo["meta"]["next_cursor"]}
        primera = False

    assert vistos == esperados


def test_total_matches_unpaginated_rows(client: TestClient) -> None:
    pagina = client.get(URL, params={"limit": 2, "vigencia": "Vigente"}).json()
    todas = client.get(URL, params={"limit": 100, "vigencia": "Vigente"}).json()

    assert pagina["meta"]["total"] == len(todas["data"]) == 4
    assert pagina["meta"]["count"] == 2


def test_detail_jsonb_identical_to_table(client: TestClient, conexion_admin: psycopg.Connection[Any]) -> None:
    dato = client.get(f"{URL}/101").json()["data"]
    fila = conexion_admin.execute(
        "SELECT institucion, otras_fuentes_normativas, documentos_requeridos, etapas_notificacion, "
        "canales_transaccionales, autenticacion_usuarios FROM cpat.v_registros WHERE id = 101"
    ).fetchone()
    assert fila is not None

    institucion, otras_fuentes, documentos, etapas, canales, autenticacion = fila
    assert dato["institucion"] == institucion
    assert dato["otras_fuentes_normativas"] == otras_fuentes  # con la llave "tipo" repetida, intacta
    assert dato["documentos_requeridos"] == documentos
    assert dato["etapas_notificacion"] == etapas
    assert dato["canales_transaccionales"] == canales
    assert dato["autenticacion_usuarios"] == autenticacion
    assert dato["fecha_creacion"] == "2024-01-10T09:00:00-03:00"


def test_page_row_equals_detail(client: TestClient) -> None:
    en_pagina = next(r for r in client.get(URL).json()["data"] if r["id"] == 101)

    assert en_pagina == client.get(f"{URL}/101").json()["data"]


def test_incomplete_and_unknown_type(client: TestClient) -> None:
    incompleto = client.get(f"{URL}/103").json()["data"]
    desconocido = client.get(f"{URL}/104").json()["data"]

    assert incompleto["requiere_documentos"] == "Sí"
    assert incompleto["documentos_requeridos"] is None
    assert incompleto["requiere_otras_fuentes"] == "Sí"
    assert incompleto["otras_fuentes_normativas"] is None
    assert desconocido["tipo_procedimiento"] == {"id": "XX", "descripcion": None}
    assert desconocido["fecha_creacion"] is None


@pytest.mark.parametrize("registro_id", [105, 106, 999999])
def test_unpublished_or_missing_is_404(client: TestClient, registro_id: int) -> None:
    respuesta = client.get(f"{URL}/{registro_id}")

    assert respuesta.status_code == 404
    assert respuesta.headers["content-type"] == "application/problem+json"


def test_conditional_cache_against_the_database(client: TestClient) -> None:
    primera = client.get(URL)

    segunda = client.get(URL, headers={"If-None-Match": primera.headers["etag"]})

    assert segunda.status_code == 304
    assert primera.headers["last-modified"] == "Mon, 16 Nov 2026 14:35:03 GMT"
