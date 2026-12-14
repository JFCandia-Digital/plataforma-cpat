"""Instituciones contra la base: solo las validadas, `nivel` y ministerio como en la 0166, filtros, orden y 404."""

from fastapi.testclient import TestClient

from tests.integration.conftest import ids

LISTADO = "/api/v1/instituciones"
# Fixtures: 600 (agencia, ministerio 1), 230 (municipalidad, ministerio "sin dato") y 610 (no vigente) están
# validadas. El ministerio 1, la 620 (período en estado 3) y la 999 no.
AGENCIA = {
    "id": 600,
    "codigo": "PE-AGN-00600",
    "nombre": "Agencia de Prueba",
    "sigla": "AGP",
    "nivel": "nivel_central",
    "codigo_ministerio": "PE-MIN-00001",
    "ministerio": "Ministerio de Prueba",
    "vigencia": "vigente",
}


def test_lists_only_institutions_validated_by_the_authority(client: TestClient) -> None:
    respuesta = client.get(LISTADO, params={"sort": "id"})

    assert respuesta.status_code == 200
    assert ids(respuesta) == [230, 600, 610]
    assert respuesta.json()["meta"]["total"] == 3


def test_fields_are_computed_like_the_institution_of_the_records(client: TestClient) -> None:
    por_id = {fila["id"]: fila for fila in client.get(LISTADO).json()["data"]}
    del_registro = client.get("/api/v1/instituciones/id/600/registros").json()["data"][0]["institucion"]

    assert por_id[600] == AGENCIA
    assert {campo: AGENCIA[campo] for campo in del_registro} == del_registro
    # Municipalidad, sin sigla ("") y con ministerio "sin dato"
    assert por_id[230] == {
        "id": 230,
        "codigo": "PE-MUN-00230",
        "nombre": "Municipalidad de Prueba",
        "sigla": None,
        "nivel": "municipalidad",
        "codigo_ministerio": None,
        "ministerio": None,
        "vigencia": "vigente",
    }
    assert (por_id[610]["vigencia"], por_id[610]["sigla"]) == ("no_vigente", None)


def test_filters(client: TestClient) -> None:
    def con(**params: str) -> list[int]:
        return ids(client.get(LISTADO, params={**params, "sort": "id"}))

    assert con(nivel="municipalidad") == [230]
    assert con(nivel="nivel_central") == [600, 610]
    assert con(vigencia="no_vigente") == [610]
    assert con(codigo=" pe-agn-00600 ") == [600]
    assert con(codigo_ministerio="PE-MIN-00001") == [600, 610]
    assert con(codigo="PE-SER-00620") == []  # existe, pero no está validada


def test_sort_and_cursor(client: TestClient) -> None:
    primera = client.get(LISTADO, params={"sort": "-nombre", "limit": 2}).json()
    segunda = client.get(primera["links"]["next"]).json()

    nombres = [fila["nombre"] for fila in primera["data"] + segunda["data"]]
    assert nombres == ["Servicio Antiguo", "Municipalidad de Prueba", "Agencia de Prueba"]
    assert segunda["links"]["next"] is None


def test_detail(client: TestClient) -> None:
    respuesta = client.get(f"{LISTADO}/600")

    assert respuesta.status_code == 200
    assert respuesta.json() == {"data": AGENCIA}
    assert respuesta.headers["etag"].startswith('W/"')


def test_detail_of_an_institution_that_is_not_published_is_404(client: TestClient) -> None:
    for id_institucion in (1, 620, 999, 12345):
        assert client.get(f"{LISTADO}/{id_institucion}").status_code == 404, id_institucion


def test_etag_revalidation(client: TestClient) -> None:
    for url in (LISTADO, f"{LISTADO}/600"):
        etag = client.get(url).headers["etag"]
        assert client.get(url, headers={"If-None-Match": etag}).status_code == 304, url
