"""Lo que el código espera de la base, comparado con la base real. Solo lecturas, con el rol de la API."""

from typing import Any

import psycopg
import pytest
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from public_api.db.tables import COLUMNAS_T_TRANSACCIONES, v_registros
from public_api.repositories.registros import FILTROS_RESPUESTAS
from public_api.schemas.registros import EtapaNotificacion, RegistrosQuery

FILTROS_FIJOS = {
    "id",
    "codigo",
    "nombre",
    "tipo_id",
    "tipo_descripcion",
    "estado",
    "vigencia",
    "usa_notificador_estado",
}

# Lo que necesita leer la API (y f_transacciones, que corre con los permisos del rol).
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
    "preguntas": [
        "id_pregunta",
        "pregunta",
        "seccion",
        "aplicacion",
        "llave_api",
        "descripcion_api",
        "busqueda_api",
        "secuencia",
        "fecha_actualizacion",
    ],
    "alternativas": ["id_pregunta", "id_alternativa", "labels", "descripcion_api", "orden_alternativa"],
}

# Llaves documentadas en la descripción de cada grupo (schemas/registros.py).
LLAVES_OTRAS_FUENTES = {"tipo", "nombre", "url"}
LLAVES_DOCUMENTOS = {
    "interopera",
    "via_interoperabilidad",
    "institucion_proveedora",
    "servicio_web",
    "dato_solicitado",
    "tipo_informacion",
    "documento",
}

TIPOS_SQLALCHEMY = {JSONB: "jsonb", sa.Integer: "integer", sa.Text: "text", sa.String: "character varying"}


def filas(conexion: psycopg.Connection[Any], consulta: str, *params: Any) -> list[tuple[Any, ...]]:
    return conexion.execute(consulta, params).fetchall()  # type: ignore[arg-type]


def tipo_pg(columna: sa.ColumnClause[Any]) -> str:
    return next(nombre for tipo, nombre in TIPOS_SQLALCHEMY.items() if isinstance(columna.type, tipo))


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
    funcion = "cpat.f_transacciones(integer, integer, integer)"
    if not filas(conexion, "SELECT has_function_privilege(%s, 'EXECUTE')", funcion)[0][0]:
        faltan.append(f"GRANT EXECUTE ON FUNCTION {funcion}")

    assert faltan == [], f"Al rol le faltan permisos (ver docs/base_de_datos.md): {faltan}"


# --- estructura ---


def test_v_registros_columns_match_tables_py(conexion: psycopg.Connection[Any]) -> None:
    reales = filas(
        conexion,
        "SELECT a.attname, format_type(a.atttypid, NULL) FROM pg_attribute a "
        "WHERE a.attrelid = 'cpat.v_registros'::regclass AND a.attnum > 0 AND NOT a.attisdropped ORDER BY a.attnum",
    )
    esperadas = [(columna.name, tipo_pg(columna)) for columna in v_registros.columns]

    nombres_reales = {nombre for nombre, _ in reales}
    pistas = []
    if "tipo_procedimiento" not in nombres_reales:
        pistas.append("la vista no tiene `tipo_procedimiento` (jsonb): falta la migración 0163 o la 0164")
    if len(reales) != len(esperadas):
        pistas.append(f"la vista tiene {len(reales)} columnas y el código espera {len(esperadas)}: ¿falta la 0159?")
    assert reales == esperadas, f"cpat.v_registros no es la que espera db/tables.py. {' '.join(pistas)}"


def test_f_transacciones_type_and_signature(conexion: psycopg.Connection[Any]) -> None:
    atributos = [
        nombre
        for (nombre,) in filas(
            conexion,
            "SELECT a.attname FROM pg_attribute a JOIN pg_type t ON t.typrelid = a.attrelid "
            "WHERE t.typname = 't_transacciones' AND t.typnamespace = 'cpat'::regnamespace "
            "AND a.attnum > 0 AND NOT a.attisdropped ORDER BY a.attnum",
        )
    ]
    nuevas = {"nivel_institucion", "ministerio", "codigo_ministerio"}
    assert nuevas <= set(atributos), f"t_transacciones sin {sorted(nuevas - set(atributos))}: falta la migración 0153"
    assert len(atributos) == 37
    usadas = [columna.name for columna in COLUMNAS_T_TRANSACCIONES]
    assert usadas == atributos, "db/tables.py (COLUMNAS_T_TRANSACCIONES) no sigue el orden de cpat.t_transacciones"

    firma = filas(
        conexion,
        "SELECT pg_get_function_identity_arguments('cpat.f_transacciones'::regproc)",
    )[0][0]
    assert firma == "_tipo_institucion integer, _id_institucion integer, _anio integer"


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


# --- llaves de los jsonb ---


def llaves(conexion: psycopg.Connection[Any], expresion: str) -> set[str]:
    return {fila[0] for fila in filas(conexion, f"SELECT DISTINCT {expresion}")}


def test_institucion_and_tipo_keys(conexion: psycopg.Connection[Any]) -> None:
    institucion = llaves(conexion, "jsonb_object_keys(institucion) FROM cpat.v_registros")
    tipo = llaves(conexion, "jsonb_object_keys(tipo_procedimiento) FROM cpat.v_registros")

    assert institucion == {"codigo", "nombre", "nivel", "codigo_ministerio", "ministerio"}
    assert tipo == {"id", "descripcion"}


@pytest.mark.parametrize(
    ("columna", "documentadas"),
    [("otras_fuentes_normativas", LLAVES_OTRAS_FUENTES), ("documentos_requeridos", LLAVES_DOCUMENTOS)],
)
def test_group_keys_are_documented(conexion: psycopg.Connection[Any], columna: str, documentadas: set[str]) -> None:
    encontradas = llaves(
        conexion,
        f"jsonb_object_keys(objeto) FROM cpat.v_registros, jsonb_array_elements({columna}) AS elemento, "
        f"jsonb_array_elements(elemento) AS objeto WHERE jsonb_typeof({columna}) = 'array'",
    )

    assert encontradas <= documentadas, f"{columna} trae llaves sin documentar: {sorted(encontradas - documentadas)}"


def test_etapas_keys_match_the_model(conexion: psycopg.Connection[Any]) -> None:
    encontradas = llaves(
        conexion,
        "jsonb_object_keys(etapa) FROM cpat.v_registros, jsonb_array_elements(etapas_notificacion) AS etapa "
        "WHERE jsonb_typeof(etapas_notificacion) = 'array'",
    )

    assert encontradas <= set(EtapaNotificacion.model_fields)


# --- desempate del cursor de transacciones ---


@pytest.mark.parametrize(("tipo", "nombre"), [(0, "nivel central"), (1, "municipios")])
def test_transacciones_tie_break_is_unique_and_not_null(
    conexion: psycopg.Connection[Any], tipo: int, nombre: str
) -> None:
    # El último año con datos de ese tipo (puede no ser el mismo para nivel central y municipios).
    anios = [anio for (anio,) in filas(conexion, "SELECT DISTINCT anio FROM cpat.transacciones ORDER BY anio DESC")]
    for anio in anios:
        total, distintos, nulos = filas(
            conexion,
            "SELECT count(*), count(DISTINCT (id_registro, canal_transaccional)), "
            "count(*) FILTER (WHERE id_registro IS NULL OR canal_transaccional IS NULL) "
            "FROM cpat.f_transacciones(%s, 0, %s)",
            tipo,
            anio,
        )[0]
        if total:
            break

    assert total > 0, f"f_transacciones de {nombre} no devolvió filas en ningún año"
    assert nulos == 0, f"{nulos} filas de {nombre} {anio} con id_registro o canal NULL"
    assert distintos == total, f"(id_registro, canal_transaccional) se repite en {nombre} {anio}"


# --- filtros de respuestas contra busqueda_api ---


def test_answer_filters_match_busqueda_api(conexion: psycopg.Connection[Any]) -> None:
    en_la_base = dict(filas(conexion, "SELECT llave_api, id_pregunta FROM cpat.preguntas WHERE busqueda_api"))

    sobran = sorted(set(FILTROS_RESPUESTAS) - set(en_la_base))
    faltan = sorted(set(en_la_base) - set(FILTROS_RESPUESTAS))
    assert (sobran, faltan) == ([], []), (
        f"FILTROS_RESPUESTAS no coincide con busqueda_api = true. Sobran en el código: {sobran}; faltan: {faltan}. "
        "Agregar un filtro es un cambio minor; quitarlo va en /v2."
    )
    assert en_la_base == FILTROS_RESPUESTAS


def test_answer_filters_are_text_columns_and_do_not_clash(conexion: psycopg.Connection[Any]) -> None:
    tipos = dict(
        filas(
            conexion,
            "SELECT column_name, data_type FROM information_schema.columns "
            "WHERE table_schema = 'cpat' AND table_name = 'v_registros'",
        )
    )

    for llave in FILTROS_RESPUESTAS:
        assert tipos.get(llave) in ("text", "character varying"), f"{llave} no es columna de texto de la vista"
        assert llave not in FILTROS_FIJOS
        assert llave in RegistrosQuery.model_fields


def test_group_keys_tipo_and_nombre_stay_out_of_search(conexion: psycopg.Connection[Any]) -> None:
    """`tipo` y `nombre` no son columnas de la vista y `nombre` chocaría con el filtro del registro (la 0162)."""
    marcadas = filas(
        conexion, "SELECT llave_api FROM cpat.preguntas WHERE busqueda_api AND llave_api IN ('tipo', 'nombre')"
    )

    assert marcadas == []
