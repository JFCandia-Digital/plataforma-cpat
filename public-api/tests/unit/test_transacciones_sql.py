"""El SQL de transacciones, compilado para Postgres (sin base). Se quitan los casts para leerlo mejor."""

import re
from typing import Any

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from public_api.repositories.paginacion import Posicion
from public_api.repositories.transacciones import (
    ConsultaTransacciones,
    FiltrosTransacciones,
    LlamadaFuncion,
    PedidoTransacciones,
    build_buscar_instituciones_query,
    build_pagina_query,
)

COLUMNAS = "institucion, id, codigo, nombre, canal, vigencia_canal, meses, total, estado_transaccion, estado"


def compilar(query: sa.Select[Any]) -> tuple[str, dict[str, Any]]:
    compiled = query.compile(dialect=postgresql.dialect())  # type: ignore[no-untyped-call]
    sql = re.sub(r"::[A-Z]+", "", " ".join(str(compiled).split()))
    return sql, dict(compiled.params)


def pedido(**kwargs: Any) -> PedidoTransacciones:
    valores: dict[str, Any] = {
        "consulta": ConsultaTransacciones(
            LlamadaFuncion(anio=2025, nivel_institucion="nivel_central"), FiltrosTransacciones()
        ),
        "orden": "nombre_institucion",
        "descendente": False,
        "limite": 101,
        "posicion": None,
    }
    valores.update(kwargs)
    return PedidoTransacciones(**valores)


def test_calls_the_function_with_typed_bind_params() -> None:
    llamada = LlamadaFuncion(anio=2025, id_institucion=604, id_registro=6, codigo_registro="TR'; DROP")
    consulta = ConsultaTransacciones(llamada, FiltrosTransacciones())
    sql, params = compilar(build_pagina_query(pedido(consulta=consulta)))

    # Cada argumento con su tipo: un NULL tiene que llegar tipado para que Postgres encuentre la función.
    assert (
        "FROM cpat.f_transacciones_api(CAST(%(param_1)s AS INTEGER), CAST(NULL AS VARCHAR), "
        "CAST(%(param_2)s AS INTEGER), CAST(%(param_3)s AS INTEGER), CAST(%(param_4)s AS VARCHAR)) AS t" in sql
    )
    assert [params[f"param_{i}"] for i in (1, 2, 3, 4)] == [2025, 604, 6, "TR'; DROP"]
    assert "DROP" not in sql


def test_selects_the_function_columns_in_order() -> None:
    sql, _ = compilar(build_pagina_query(pedido()))
    select = sql.split(" FROM ")[0]

    columnas = ", ".join(f"t.{c}" for c in COLUMNAS.split(", "))
    assert select.startswith(f"SELECT {columnas}, ")
    assert "count(*) OVER () AS total_filas" in select


def test_without_filters_there_is_no_where_and_order_has_natural_tiebreak() -> None:
    sql, _ = compilar(build_pagina_query(pedido()))

    assert "WHERE" not in sql
    assert "validado_autoridad" not in sql  # lo aplica la función
    assert (
        "ORDER BY (t.institucion ->> %(institucion_1)s) IS NULL, t.institucion ->> %(institucion_1)s ASC, t.id, t.canal"
        in sql
    )


def test_total_sorts_as_bigint_column() -> None:
    sql, _ = compilar(build_pagina_query(pedido(orden="total", descendente=True)))

    assert "ORDER BY t.total IS NULL, t.total DESC, t.id, t.canal" in sql


def test_keyset_uses_both_tiebreak_columns() -> None:
    posicion = Posicion(valor="Agencia", desempate=(6, "digital"))
    sql, _ = compilar(build_pagina_query(pedido(posicion=posicion)))

    assert "(t.id, t.canal) > (%(param_" in sql


def test_filters_on_the_result() -> None:
    filtros = FiltrosTransacciones(canal="digital", vigencia_canal="no_vigente", id_estado_transaccion=4)
    consulta = ConsultaTransacciones(LlamadaFuncion(anio=2025, id_institucion=604), filtros)
    sql, params = compilar(build_pagina_query(pedido(consulta=consulta)))

    assert "t.canal = %(canal_1)s" in sql
    assert "t.vigencia_canal = %(vigencia_canal_1)s" in sql
    assert "CAST((t.estado_transaccion ->> %(estado_transaccion_1)s) AS INTEGER) = %(param_" in sql
    assert params["estado_transaccion_1"] == "id"
    assert (params["canal_1"], params["vigencia_canal_1"]) == ("digital", "no_vigente")


def test_find_institution_by_code_only() -> None:
    sql, params = compilar(build_buscar_instituciones_query("PE-SUP-00604"))

    assert sql.startswith("SELECT cpat.instituciones.id, cpat.instituciones.codigo FROM cpat.instituciones WHERE")
    assert "lower(trim(cpat.instituciones.codigo)) = lower(trim(%(trim_1)s))" in sql
    assert "descripcion" not in sql
    assert "LIMIT" in sql
    assert params["trim_1"] == "PE-SUP-00604"
