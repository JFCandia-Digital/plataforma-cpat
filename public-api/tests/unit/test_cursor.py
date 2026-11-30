import base64
import json

import pytest

from public_api.core.errors import BadRequest
from public_api.repositories.paginacion import Posicion
from public_api.repositories.registros import FiltrosRegistros
from public_api.services.cursor import armar_pagina, codificar, decodificar, huella_filtros


def test_round_trip() -> None:
    posicion = Posicion(valor="PA-0001", desempate=(7,))
    cursor = codificar("-codigo", "abc", posicion)

    assert decodificar(cursor, "-codigo", "abc") == posicion
    assert "=" not in cursor


def test_round_trip_with_null_value() -> None:
    posicion = Posicion(valor=None, desempate=(7,))

    assert decodificar(codificar("nombre", "abc", posicion), "nombre", "abc") == posicion


@pytest.mark.parametrize(
    "cursor",
    [
        "no-es-base64!!",
        base64.urlsafe_b64encode(b"no es json").decode(),
        base64.urlsafe_b64encode(json.dumps({"sort": "codigo"}).encode()).decode(),
        base64.urlsafe_b64encode(b"[1, 2]").decode(),
    ],
)
def test_damaged_cursor_is_400_on_cursor(cursor: str) -> None:
    with pytest.raises(BadRequest) as excinfo:
        decodificar(cursor, "codigo", "abc")

    assert excinfo.value.errors is not None
    assert excinfo.value.errors[0]["parameter"] == "cursor"


@pytest.mark.parametrize(("sort", "huella"), [("-codigo", "abc"), ("codigo", "otra")])
def test_cursor_from_another_query_is_400(sort: str, huella: str) -> None:
    cursor = codificar("codigo", "abc", Posicion(valor="x", desempate=(1,)))

    with pytest.raises(BadRequest) as excinfo:
        decodificar(cursor, sort, huella)

    assert excinfo.value.errors is not None
    assert excinfo.value.errors[0]["parameter"] == "cursor"


def test_huella_changes_with_filters() -> None:
    assert huella_filtros(FiltrosRegistros()) == huella_filtros(FiltrosRegistros())
    assert huella_filtros(FiltrosRegistros()) != huella_filtros(FiltrosRegistros(codigo="x"))
    assert huella_filtros(FiltrosRegistros()) != huella_filtros(FiltrosRegistros(codigo_institucion="x"))


def test_armar_pagina_without_extra_row_has_no_next() -> None:
    filas = [{"id": 1, "valor_orden": "a"}, {"id": 2, "valor_orden": "b"}]

    pagina = armar_pagina(filas, limite=2, sort="codigo", huella="h", desempate=["id"])

    assert pagina.next_cursor is None
    assert len(pagina.filas) == 2


def test_armar_pagina_with_extra_row_points_to_last_shown() -> None:
    filas = [{"id": 1, "valor_orden": "a"}, {"id": 2, "valor_orden": "b"}, {"id": 3, "valor_orden": "c"}]

    pagina = armar_pagina(filas, limite=2, sort="codigo", huella="h", desempate=["id"])

    assert [f["id"] for f in pagina.filas] == [1, 2]
    assert pagina.next_cursor is not None
    assert decodificar(pagina.next_cursor, "codigo", "h") == Posicion(valor="b", desempate=(2,))
