"""El SQL de registros, compilado para Postgres (sin base). Se quitan los casts (`::VARCHAR`) para leerlo mejor."""

import re
from typing import Any

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from public_api.repositories.paginacion import Posicion
from public_api.repositories.registros import (
    FiltrosRegistros,
    PedidoPagina,
    build_pagina_query,
    build_registro_query,
    build_total_query,
)

COLUMNAS = (
    "id, codigo, tipo_procedimiento, id_codificador, institucion, nomina, fecha_creacion, fecha_actualizacion, "
    "vigencia, fecha_fin_vigencia, estado"
)


def compilar(query: sa.Select[Any]) -> tuple[str, dict[str, Any]]:
    compiled = query.compile(dialect=postgresql.dialect())  # type: ignore[no-untyped-call]
    sql = re.sub(r"::[A-Z]+", "", " ".join(str(compiled).split()))
    return sql, dict(compiled.params)


def pedido(**kwargs: Any) -> PedidoPagina:
    valores: dict[str, Any] = {
        "filtros": FiltrosRegistros(),
        "orden": "codigo",
        "descendente": False,
        "limite": 101,
        "posicion": None,
    }
    valores.update(kwargs)
    return PedidoPagina(**valores)


def test_page_reads_all_view_columns_with_stable_order() -> None:
    sql, _ = compilar(build_pagina_query(pedido()))

    columnas = ", ".join(f"cpat.v_registros.{c}" for c in COLUMNAS.split(", "))
    select, desde = sql.removeprefix("SELECT ").split(" FROM ", 1)
    assert select == f"{columnas}, cpat.v_registros.codigo AS valor_orden"
    assert desde.startswith("cpat.v_registros ")
    assert "WHERE" not in sql
    assert (
        "ORDER BY cpat.v_registros.codigo IS NULL, cpat.v_registros.codigo ASC, cpat.v_registros.id "
        "LIMIT %(param_1)s" in sql
    )
    assert "OFFSET" not in sql
    assert "OVER" not in sql


def test_descending_sort_on_institution_name() -> None:
    sql, _ = compilar(build_pagina_query(pedido(orden="nombre_institucion", descendente=True)))

    assert "ORDER BY (cpat.v_registros.institucion ->> %(institucion_1)s) IS NULL" in sql
    assert "cpat.v_registros.institucion ->> %(institucion_1)s DESC, cpat.v_registros.id" in sql


def test_keyset_condition_uses_bind_params() -> None:
    sql, params = compilar(build_pagina_query(pedido(posicion=Posicion(valor="PA'; DROP", desempate=(7,)))))

    assert "cpat.v_registros.codigo > %(codigo_1)s" in sql
    assert "cpat.v_registros.codigo = %(codigo_2)s AND (cpat.v_registros.id) > (%(param_1)s)" in sql
    assert "OR cpat.v_registros.codigo IS NULL" in sql
    assert params["codigo_1"] == "PA'; DROP"
    assert "DROP" not in sql


def test_keyset_condition_after_a_null_value() -> None:
    posicion = Posicion(valor=None, desempate=(7,))
    sql, _ = compilar(build_pagina_query(pedido(orden="fecha_creacion", posicion=posicion)))

    assert "cpat.v_registros.fecha_creacion IS NULL AND (cpat.v_registros.id) > (%(param_1)s)" in sql


def test_record_and_institution_filters_are_bind_params() -> None:
    filtros = FiltrosRegistros(
        id=5,
        codigo="PA-1",
        tipo_id="TR",
        id_institucion=604,
        codigo_institucion="PE-SUP-00604",
        nivel_institucion="municipalidad",
    )
    sql, params = compilar(build_pagina_query(pedido(filtros=filtros)))

    assert "cpat.v_registros.id = %(id_1)s" in sql
    # Columna y valor sin mayúsculas ni espacios en los extremos.
    assert "lower(trim(cpat.v_registros.codigo)) = lower(trim(%(trim_1)s))" in sql
    assert "(cpat.v_registros.tipo_procedimiento ->> %(tipo_procedimiento_1)s) = %(param_" in sql
    assert params["tipo_procedimiento_1"] == "id"
    assert "CAST((cpat.v_registros.institucion ->> %(institucion_1)s) AS INTEGER) = %(param_" in sql
    assert params["institucion_1"] == "id"
    assert "lower(trim((cpat.v_registros.institucion ->> %(institucion_2)s))) = lower(" in sql
    assert params["institucion_2"] == "codigo"
    assert "(cpat.v_registros.institucion ->> %(institucion_3)s) = %(param_" in sql
    assert params["institucion_3"] == "nivel"
    assert "PE-SUP-00604" not in sql
    assert "municipalidad" not in sql
    assert "respuestas" not in sql


def test_answer_filter_uses_the_answers_table() -> None:
    sql, params = compilar(build_pagina_query(pedido(filtros=FiltrosRegistros(preguntas=(42,), id_alternativa=140))))

    assert (
        "cpat.v_registros.id IN (SELECT cpat.respuestas.id_procedimiento FROM cpat.respuestas "
        "WHERE cpat.respuestas.id_pregunta IN (__[POSTCOMPILE_id_pregunta_1]) "
        "AND cpat.respuestas.id_alternativa = %(id_alternativa_1)s)" in sql
    )
    assert params["id_pregunta_1"] == [42]
    assert params["id_alternativa_1"] == 140
    assert "nomina" not in sql.split(" WHERE ", 1)[1]


def test_answer_filter_without_alternative() -> None:
    sql, params = compilar(build_pagina_query(pedido(filtros=FiltrosRegistros(preguntas=(4, 6, 8)))))

    assert "WHERE cpat.respuestas.id_pregunta IN (__[POSTCOMPILE_id_pregunta_1]))" in sql
    assert "id_alternativa" not in sql
    assert params["id_pregunta_1"] == [4, 6, 8]


def test_total_is_a_separate_count_without_window() -> None:
    sql, _ = compilar(build_total_query(FiltrosRegistros(preguntas=(42,))))

    assert sql.startswith("SELECT count(*) AS count_1 FROM cpat.v_registros WHERE cpat.v_registros.id IN (SELECT")
    assert "OVER" not in sql
    assert "ORDER BY" not in sql


def test_detail_by_id() -> None:
    sql, params = compilar(build_registro_query(42))

    assert sql.endswith("FROM cpat.v_registros WHERE cpat.v_registros.id = %(id_1)s")
    assert params["id_1"] == 42
