"""Contrato: la spec versionada está al día (snapshot) y la API la cumple (schemathesis).

schemathesis genera solicitudes desde la spec y valida que cada respuesta la cumpla. Corre con los repositorios
falsos (sin base).
"""

import schemathesis
from hypothesis import settings
from schemathesis.config import SchemathesisConfig

from public_api.main import create_app
from public_api.repositories.instituciones import InstitucionesRepository
from public_api.repositories.preguntas_respuestas import PreguntasRespuestasRepository
from public_api.repositories.registros import RegistrosRepository
from public_api.repositories.transacciones import TransaccionesRepository
from public_api.spec import SPEC_PATH, render_spec
from tests.conftest import make_settings
from tests.fakes import (
    FakeInstitucionesRepository,
    FakePreguntasRepository,
    FakeRegistrosRepository,
    FakeTransaccionesRepository,
    fila_institucion,
    fila_pregunta,
    fila_registro,
    fila_transaccion,
)


def test_versioned_spec_is_up_to_date() -> None:
    """Si falla: `just public-api-openapi` y commitear openapi/openapi.json."""
    assert SPEC_PATH.read_text(encoding="utf-8") == render_spec()


# --- schemathesis ---

app = create_app(make_settings())
app.dependency_overrides[PreguntasRespuestasRepository] = lambda: FakePreguntasRepository([fila_pregunta()])
app.dependency_overrides[RegistrosRepository] = lambda: FakeRegistrosRepository(
    [fila_registro(id=1), fila_registro(id=2)]
)
app.dependency_overrides[TransaccionesRepository] = lambda: FakeTransaccionesRepository([fila_transaccion()])
app.dependency_overrides[InstitucionesRepository] = lambda: FakeInstitucionesRepository(
    [fila_institucion(id=604), fila_institucion(id=230, codigo="PE-MUN-00230", nivel="municipalidad")]
)

# Datos válidos pueden dar 2XX, 400 (por ejemplo un año sin datos o un cursor ajeno), 404 o 429. También 304:
# schemathesis genera `If-None-Match: *` y fechas en `If-Modified-Since`, y eso es una revalidación válida.
CONFIG = SchemathesisConfig.from_dict(
    {"checks": {"positive_data_acceptance": {"expected-statuses": ["2XX", "304", "400", "404", "429"]}}}
)
schema = schemathesis.openapi.from_asgi("/openapi.json", app, config=CONFIG)


@schema.parametrize()
@settings(max_examples=40, deadline=None)
def test_api_cumple_la_spec(case: schemathesis.Case) -> None:
    case.call_and_validate()
