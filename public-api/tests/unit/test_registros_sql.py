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

BASE = "cpat.v_registros.validado_autoridad = %(validado_autoridad_1)s AND cpat.v_registros.codigo IS NOT NULL"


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


def test_page_reads_the_view_with_base_filter_and_stable_order() -> None:
    sql, params = compilar(build_pagina_query(pedido()))

    assert "FROM cpat.v_registros" in sql
    assert BASE in sql
    assert params["validado_autoridad_1"] == "Sí"
    assert (
        "ORDER BY cpat.v_registros.codigo IS NULL, cpat.v_registros.codigo ASC, cpat.v_registros.id "
        "LIMIT %(param_1)s" in sql
    )
    assert "OFFSET" not in sql
    assert "OVER" not in sql
    assert "validado_autoridad," not in sql.split("FROM")[0]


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
    sql, _ = compilar(build_pagina_query(pedido(orden="nombre", posicion=Posicion(valor=None, desempate=(7,)))))

    assert "cpat.v_registros.nombre IS NULL AND (cpat.v_registros.id) > (%(param_1)s)" in sql


def test_filters_are_bind_params_and_normalized() -> None:
    filtros = FiltrosRegistros(
        id=5,
        codigo="PA-1",
        tipo_id="TR",
        tipo_descripcion="Otra Tramitación",
        vigencia="Vigente",
        pago_asociado=" sí ",
        codigo_institucion="PE-MUN-00230",
    )
    sql, params = compilar(build_pagina_query(pedido(filtros=filtros)))

    assert "cpat.v_registros.id = %(id_1)s" in sql
    # Columna y valor sin mayúsculas ni espacios en los extremos.
    assert "lower(trim(cpat.v_registros.codigo)) = lower(trim(%(trim_2)s))" in sql
    assert "(cpat.v_registros.tipo_procedimiento ->> %(tipo_procedimiento_1)s) = %(param_" in sql
    assert params["tipo_procedimiento_1"] == "id"
    assert params["tipo_procedimiento_2"] == "descripcion"
    assert "lower(trim(cpat.v_registros.pago_asociado)) = lower(" in sql
    assert "lower(trim((cpat.v_registros.institucion ->> %(institucion_1)s))) = lower(" in sql
    assert params["institucion_1"] == "codigo"
    assert "PE-MUN-00230" not in sql
    assert "sí" not in sql


def test_total_is_a_separate_count_without_window() -> None:
    sql, _ = compilar(build_total_query(FiltrosRegistros(pago_asociado="Sí")))

    assert sql.startswith("SELECT count(*) AS count_1 FROM cpat.v_registros WHERE")
    assert BASE in sql
    assert "OVER" not in sql
    assert "ORDER BY" not in sql


def test_detail_uses_base_filter() -> None:
    sql, params = compilar(build_registro_query(42))

    assert BASE in sql
    assert "cpat.v_registros.id = %(id_1)s" in sql
    assert params["id_1"] == 42
