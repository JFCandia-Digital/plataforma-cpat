import re

import pytest
from pydantic import ValidationError

from public_api.schemas.common import InstitucionResponse, Orden, TipoRegistro, parse_sort, sort_pattern
from public_api.schemas.preguntas_respuestas import aplicaciones_de, tipos_registro

COMUN = TipoRegistro.FUNCION_COMUN
ESPECIFICA = TipoRegistro.FUNCION_ESPECIFICA
OTRA = TipoRegistro.OTRA_TRAMITACION


@pytest.mark.parametrize(
    ("aplicacion", "esperado"),
    [
        ("solo_pa", [COMUN, ESPECIFICA]),
        ("solo_tramite", [ESPECIFICA, OTRA]),
        ("pa_tramite", [COMUN, ESPECIFICA, OTRA]),
        ("  SOLO_PA ", [COMUN, ESPECIFICA]),
        (None, [COMUN, ESPECIFICA, OTRA]),
        ("", [COMUN, ESPECIFICA, OTRA]),
        ("   ", [COMUN, ESPECIFICA, OTRA]),
        ("otra_cosa", []),
    ],
)
def test_tipos_registro(aplicacion: str | None, esperado: list[TipoRegistro]) -> None:
    assert tipos_registro(aplicacion) == esperado


@pytest.mark.parametrize("aplicacion", ["solo_pa", "solo_tramite", "pa_tramite", None, "", "  ", " Solo_Tramite", "x"])
@pytest.mark.parametrize("tipo", list(TipoRegistro))
def test_filter_matches_field(aplicacion: str | None, tipo: TipoRegistro) -> None:
    """Una pregunta pasa el filtro de un tipo si y solo si ese tipo está en su campo `tipo_registro`."""
    normalizada = (aplicacion or "").strip().lower()

    assert (normalizada in aplicaciones_de(tipo)) == (tipo in tipos_registro(aplicacion))


def test_aplicaciones_de_includes_empty_for_all_types() -> None:
    for tipo in TipoRegistro:
        assert "" in aplicaciones_de(tipo)
        assert "pa_tramite" in aplicaciones_de(tipo)
    assert "solo_pa" not in aplicaciones_de(OTRA)
    assert "solo_tramite" not in aplicaciones_de(COMUN)


def test_sort_pattern_accepts_only_allowed_fields() -> None:
    pattern = re.compile(sort_pattern(["secuencia", "seccion"]))

    assert pattern.match("secuencia")
    assert pattern.match("-seccion")
    assert not pattern.match("descripcion")
    assert not pattern.match("--secuencia")
    assert not pattern.match("secuencia,seccion")


def test_parse_sort() -> None:
    assert parse_sort("secuencia") == Orden(campo="secuencia", descendente=False)
    assert parse_sort("-seccion") == Orden(campo="seccion", descendente=True)


def test_institucion_has_the_keys_of_the_view_in_order() -> None:
    institucion = {
        "id": 604,
        "codigo": "PE-SUP-00604",
        "nombre": "Superintendencia",
        "nivel": "nivel_central",
        "codigo_ministerio": "PE-MIN-00539",
        "ministerio": "Ministerio",
    }

    assert InstitucionResponse.model_validate(institucion).model_dump(mode="json") == institucion
    assert list(InstitucionResponse.model_fields) == list(institucion)


@pytest.mark.parametrize("nivel", ["municipalidad", "nivel_central", None])
def test_institucion_levels(nivel: str | None) -> None:
    institucion = InstitucionResponse(
        id=None, codigo=None, nombre=None, nivel=nivel, codigo_ministerio=None, ministerio=None
    )

    assert institucion.nivel == nivel


@pytest.mark.parametrize("nivel", ["Municipalidad", "Nivel central", "otro"])
def test_institucion_rejects_old_level_labels(nivel: str) -> None:
    with pytest.raises(ValidationError):
        InstitucionResponse(id=1, codigo=None, nombre=None, nivel=nivel, codigo_ministerio=None, ministerio=None)
