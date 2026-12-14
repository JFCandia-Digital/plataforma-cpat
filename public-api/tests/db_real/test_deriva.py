"""Lo que el código espera de la base, comparado con la base real. Solo lecturas, con el rol de la API."""

from typing import Any

import psycopg
import pytest
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.dialects.postgresql import JSON, JSONB

from public_api.db.tables import COLUMNAS_F_TRANSACCIONES_API, instituciones, v_registros
from public_api.repositories.instituciones import COLUMNAS_RESPUESTA as COLUMNAS_INSTITUCION
from public_api.schemas.common import InstitucionResponse, NivelInstitucion
from public_api.schemas.registros import (
    PREGUNTAS_FILTRABLES,
    AlternativaNomina,
    NominaResponse,
    RespuestaNomina,
    Vigencia,
)
from public_api.schemas.transacciones import Canal, VigenciaCanal

# Lo que necesita leer la API (y f_transacciones_api, que corre con los permisos del rol).
TABLAS_COMPLETAS = [
    "v_registros",
    "instituciones",
    "procedimiento_administrativo",
    "transacciones",
    "respuestas",
    "canales",
    "periodos",
    "periodos_instituciones",
]
COLUMNAS = {
    # tipo_respuesta_render solo lo lee este test (para PREGUNTAS_FILTRABLES); la API no lo publica.
    "preguntas": [
        "id_pregunta",
        "pregunta",
        "seccion",
        "aplicacion",
        "llave_api",
        "descripcion_api",
        "secuencia",
        "fecha_actualizacion",
        "tipo_respuesta_render",
    ],
    "alternativas": ["id_pregunta", "id_alternativa", "labels", "descripcion_api", "orden_alternativa"],
}
FUNCIONES = [
    # Desde la 0173 no llama a cpat.f_transacciones: el rol solo necesita EXECUTE sobre esta.
    "cpat.f_transacciones_api(integer, character varying, integer, integer, character varying)",
]

# Qué preguntas van a qué grupo de `nomina` (migración 0166). Las demás van a caracterización, salvo 16 y 17.
FUERA_DE_CARACTERIZACION = [
    43,
    84,
    85,
    86,
    87,
    88,
    89,
    90,
    91,
    92,
    93,
    94,
    95,
    97,
    99,
    36,
    37,
    73,
    74,
    12,
    13,
    65,
    16,
    17,
]
# Sin alternativas que filtrar: las de texto (la vista publica su id_alternativa en null) y los selects de integración.
TIPOS_NO_FILTRABLES = ["text", "text-area", "number", "date", "select-option-integration"]

# Orden: las subclases antes que sus padres (BigInteger es un Integer).
TIPOS_SQLALCHEMY = [
    (JSON, "json"),
    (sa.BigInteger, "bigint"),
    (sa.Integer, "integer"),
    (sa.Text, "text"),
    (sa.String, "character varying"),
]


def filas(conexion: psycopg.Connection[Any], consulta: str, *params: Any) -> list[tuple[Any, ...]]:
    return conexion.execute(consulta, params).fetchall()  # type: ignore[arg-type]


def tipo_pg(columna: sa.ColumnClause[Any]) -> str:
    return next(nombre for tipo, nombre in TIPOS_SQLALCHEMY if isinstance(columna.type, tipo))


def valores(conexion: psycopg.Connection[Any], expresion: str) -> set[Any]:
    return {fila[0] for fila in filas(conexion, f"SELECT DISTINCT {expresion}")}


# --- permisos ---


def test_role_can_read_everything_the_api_uses(conexion: psycopg.Connection[Any]) -> None:
    faltan = [
        f"GRANT SELECT ON cpat.{tabla}"
        for tabla in TABLAS_COMPLETAS
        if not filas(conexion, "SELECT has_table_privilege(%s, 'SELECT')", f"cpat.{tabla}")[0][0]
    ]
    faltan += [
        f"GRANT SELECT ({columna}) ON cpat.{tabla}"
        for tabla, columnas in COLUMNAS.items()
        for columna in columnas
        if not filas(conexion, "SELECT has_column_privilege(%s, %s, 'SELECT')", f"cpat.{tabla}", columna)[0][0]
    ]
    faltan += [
        f"GRANT EXECUTE ON FUNCTION {funcion}"
        for funcion in FUNCIONES
        if not filas(conexion, "SELECT has_function_privilege(%s, 'EXECUTE')", funcion)[0][0]
    ]

    assert faltan == [], f"Al rol le faltan permisos (ver docs/base_de_datos.md): {faltan}"


# --- estructura ---


def test_v_registros_columns_match_tables_py(conexion: psycopg.Connection[Any]) -> None:
    reales = filas(
        conexion,
        "SELECT a.attname, format_type(a.atttypid, NULL) FROM pg_attribute a "
        "WHERE a.attrelid = 'cpat.v_registros'::regclass AND a.attnum > 0 AND NOT a.attisdropped ORDER BY a.attnum",
    )
    esperadas = [(columna.name, tipo_pg(columna)) for columna in v_registros.columns]

    pistas = []
    if "nomina" not in {nombre for nombre, _ in reales}:
        pistas.append("la vista no tiene `nomina`: falta la migración 0166")
    assert reales == esperadas, f"cpat.v_registros no es la que espera db/tables.py. {' '.join(pistas)}"


def test_f_transacciones_api_signature_and_columns(conexion: psycopg.Connection[Any]) -> None:
    existe = filas(conexion, "SELECT to_regprocedure(%s) IS NOT NULL", FUNCIONES[0])[0][0]
    assert existe, "No existe cpat.f_transacciones_api: falta la migración 0169"

    firma, resultado = filas(
        conexion,
        "SELECT pg_get_function_identity_arguments(%s::regprocedure), pg_get_function_result(%s::regprocedure)",
        FUNCIONES[0],
        FUNCIONES[0],
    )[0]
    esperado = ", ".join(f"{columna.name} {tipo_pg(columna)}" for columna in COLUMNAS_F_TRANSACCIONES_API)

    assert firma == (
        "_anio integer, _nivel_institucion character varying, _id_institucion integer, _id_registro integer, "
        "_codigo_registro character varying"
    )
    assert resultado == f"TABLE({esperado})", "db/tables.py (COLUMNAS_F_TRANSACCIONES_API) no sigue la 0173"


def test_question_and_alternative_columns_exist(conexion: psycopg.Connection[Any]) -> None:
    for tabla, columnas in COLUMNAS.items():
        existentes = {
            nombre
            for (nombre,) in filas(
                conexion,
                "SELECT column_name FROM information_schema.columns WHERE table_schema = 'cpat' AND table_name = %s",
                tabla,
            )
        }
        faltan = set(columnas) - existentes
        pista = " (descripcion_api de alternativas viene de la migración 0165)" if tabla == "alternativas" else ""
        assert not faltan, f"cpat.{tabla} sin {sorted(faltan)}{pista}"


# --- llaves y valores de los json de la vista ---


def test_institucion_and_tipo_keys(conexion: psycopg.Connection[Any]) -> None:
    institucion = valores(conexion, "json_object_keys(institucion) FROM cpat.v_registros")
    tipo = valores(conexion, "json_object_keys(tipo_procedimiento) FROM cpat.v_registros")

    assert institucion == set(InstitucionResponse.model_fields)
    assert tipo == {"id", "descripcion"}


def test_nivel_and_vigencia_values(conexion: psycopg.Connection[Any]) -> None:
    niveles = valores(conexion, "institucion ->> 'nivel' FROM cpat.v_registros") - {None}
    vigencias = valores(conexion, "vigencia FROM cpat.v_registros") - {None}

    assert niveles <= {nivel.value for nivel in NivelInstitucion}, "nivel distinto de municipalidad/nivel_central"
    assert vigencias <= {vigencia.value for vigencia in Vigencia}, "vigencia en el formato anterior: falta la 0168"


def test_nomina_keys_match_the_models(conexion: psycopg.Connection[Any]) -> None:
    grupos = valores(conexion, "json_object_keys(nomina) FROM cpat.v_registros")
    respuestas = valores(
        conexion,
        "json_object_keys(r) FROM cpat.v_registros, json_array_elements(nomina -> 'caracterizacion') AS r",
    )
    alternativas = valores(
        conexion,
        "json_object_keys(a) FROM cpat.v_registros, json_array_elements(nomina -> 'caracterizacion') AS r, "
        "json_array_elements(r -> 'alternativas') AS a",
    )

    assert grupos == set(NominaResponse.model_fields)
    assert respuestas == set(RespuestaNomina.model_fields)
    assert alternativas == set(AlternativaNomina.model_fields)


# --- filtros de nomina ---


def test_filterable_questions_follow_the_form_definition(conexion: psycopg.Connection[Any]) -> None:
    """Desde la definición de las preguntas, no desde los datos: una pregunta sin respuestas sigue siendo filtro."""
    en_la_base = [
        id_pregunta
        for (id_pregunta,) in filas(
            conexion,
            "SELECT id_pregunta FROM cpat.preguntas WHERE id_pregunta <> ALL (%s) "
            "AND coalesce(tipo_respuesta_render, '') <> ALL (%s) ORDER BY id_pregunta",
            FUERA_DE_CARACTERIZACION,
            TIPOS_NO_FILTRABLES,
        )
    ]

    sobran = sorted(set(PREGUNTAS_FILTRABLES) - set(en_la_base))
    faltan = sorted(set(en_la_base) - set(PREGUNTAS_FILTRABLES))
    assert (sobran, faltan) == ([], []), (
        f"PREGUNTAS_FILTRABLES no coincide con las preguntas de caracterización con alternativas. Sobran en el "
        f"código: {sobran}; faltan: {faltan}. Agregar una es un cambio minor; quitarla va en /v2."
    )


# --- transacciones ---


@pytest.mark.parametrize("nivel", ["nivel_central", "municipalidad"])
def test_transacciones_tie_break_is_unique_and_values_match_the_enums(
    conexion: psycopg.Connection[Any], nivel: str
) -> None:
    # El último año con datos de ese nivel (puede no ser el mismo para nivel central y municipios).
    anios = [anio for (anio,) in filas(conexion, "SELECT DISTINCT anio FROM cpat.transacciones ORDER BY anio DESC")]
    for anio in anios:
        total, distintos, nulos = filas(
            conexion,
            "SELECT count(*), count(DISTINCT (id, canal)), count(*) FILTER (WHERE id IS NULL OR canal IS NULL) "
            "FROM cpat.f_transacciones_api(%s, %s, NULL, NULL, NULL)",
            anio,
            nivel,
        )[0]
        if total:
            break

    assert total > 0, f"f_transacciones_api de {nivel} no devolvió filas en ningún año"
    assert nulos == 0, f"{nulos} filas de {nivel} {anio} con id o canal NULL"
    assert distintos == total, f"(id, canal) se repite en {nivel} {anio}"

    canales, vigencias_canal, vigencias = filas(
        conexion,
        "SELECT array_agg(DISTINCT canal), array_agg(DISTINCT vigencia_canal), array_agg(DISTINCT vigencia) "
        "FROM cpat.f_transacciones_api(%s, %s, NULL, NULL, NULL)",
        anio,
        nivel,
    )[0]
    assert set(canales) <= {canal.value for canal in Canal}
    assert set(vigencias_canal) - {None} <= {vigencia.value for vigencia in VigenciaCanal}
    assert set(vigencias) - {None} <= {vigencia.value for vigencia in Vigencia}


# --- instituciones ---


def test_institution_columns_exist(conexion: psycopg.Connection[Any]) -> None:
    existentes = {
        nombre
        for (nombre,) in filas(
            conexion,
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema = 'cpat' AND table_name = 'instituciones'",
        )
    }
    faltan = {columna.name for columna in instituciones.columns} - existentes

    assert not faltan, f"cpat.instituciones sin {sorted(faltan)} (db/tables.py)"


def test_instituciones_match_the_institution_of_the_records(conexion: psycopg.Connection[Any]) -> None:
    """/instituciones calcula `nivel` y el ministerio como la 0166: cada institución de v_registros sale igual."""
    publicadas = sa.select(*COLUMNAS_INSTITUCION).subquery("p")
    de_registros = sa.select(sa.cast(v_registros.c.institucion, JSONB).label("j")).distinct().subquery("v")
    j = de_registros.c.j
    campos = ["codigo", "nombre", "nivel", "codigo_ministerio", "ministerio"]
    consulta = (
        sa.select(j["id"].astext, publicadas.c.id.is_(None))
        .select_from(de_registros.outerjoin(publicadas, publicadas.c.id == sa.cast(j["id"].astext, sa.Integer)))
        .where(sa.or_(publicadas.c.id.is_(None), *(j[c].astext.is_distinct_from(publicadas.c[c]) for c in campos)))
        .limit(10)
    )
    sql = str(consulta.compile(dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}))  # type: ignore[no-untyped-call]

    diferencias = filas(conexion, sql)

    assert diferencias == [], (
        "Instituciones de v_registros que /instituciones no publica (True) o publica distinto (False): "
        f"{diferencias}. Revisa la derivación de repositories/instituciones.py contra la última migración de la vista."
    )
