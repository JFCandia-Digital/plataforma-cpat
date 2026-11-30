"""El SQL de transacciones, compilado para Postgres (sin base). Se quitan los casts para leerlo mejor."""

import re
from typing import Any

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from public_api.repositories.paginacion import Posicion
from public_api.repositories.transacciones import (
    BusquedaInstitucion,
    ConsultaTransacciones,
    FiltrosTransacciones,
    LlamadaFuncion,
    PedidoTransacciones,
    build_buscar_instituciones_query,
    build_buscar_registro_query,
    build_pagina_query,
)

OCULTOS = [
    "validado_ctd",
    "tipo_institucion",
    "detalle_tipo_institucion",
    "grupo_ltd",
    "sigla",
    "region",
    "tipologia_subdere",
    "estado_transaccion_id",
    "clasificacion_bid",
    "afecta_ltd",
    "seguimiento_ltd",
]


def compilar(query: sa.Select[Any]) -> tuple[str, dict[str, Any]]:
    compiled = query.compile(dialect=postgresql.dialect())  # type: ignore[no-untyped-call]
    sql = re.sub(r"::[A-Z]+", "", " ".join(str(compiled).split()))
    return sql, dict(compiled.params)


def pedido(**kwargs: Any) -> PedidoTransacciones:
    valores: dict[str, Any] = {
        "consulta": ConsultaTransacciones(LlamadaFuncion(0, 0, 2025), FiltrosTransacciones()),
        "orden": "nombre_institucion",
        "descendente": False,
        "limite": 101,
        "posicion": None,
    }
    valores.update(kwargs)
    return PedidoTransacciones(**valores)


def test_calls_the_function_with_bind_params() -> None:
    sql, params = compilar(build_pagina_query(pedido()))

    assert "FROM cpat.f_transacciones(%(f_transacciones_1)s, %(f_transacciones_2)s, %(f_transacciones_3)s) AS t" in sql
    assert [params["f_transacciones_1"], params["f_transacciones_2"], params["f_transacciones_3"]] == [0, 0, 2025]


def test_selects_only_published_columns_with_public_names() -> None:
    sql, _ = compilar(build_pagina_query(pedido()))
    select = sql.split(" FROM ")[0]

    assert "jsonb_build_object(" in select
    assert "AS institucion" in select
    for renombre in ("t.estado_registro AS estado", "t.id_registro AS id", "t.codigo_registro AS codigo"):
        assert renombre in select
    assert "t.nombre_registro AS nombre" in select
    assert "t.canal_transaccional AS canal" in select
    assert "t.enero" in select
    assert "t.diciembre" in select
    assert "t.total" in select
    assert "count(*) OVER () AS total_filas" in select
    for oculto in OCULTOS:
        assert f"t.{oculto}" not in select
    assert "t.validado_autoridad" not in select


def test_always_filters_validated_and_orders_with_natural_tiebreak() -> None:
    sql, params = compilar(build_pagina_query(pedido()))

    assert "WHERE t.validado_autoridad = %(validado_autoridad_1)s" in sql
    assert params["validado_autoridad_1"] == "Sí"
    assert (
        "ORDER BY t.nombre_institucion IS NULL, t.nombre_institucion ASC, t.id_registro, t.canal_transaccional" in sql
    )
    assert "ordinality" not in sql


def test_total_sorts_as_number() -> None:
    sql, _ = compilar(build_pagina_query(pedido(orden="total", descendente=True)))

    assert "CASE WHEN (t.total ~ %(total_1)s) THEN CAST(t.total AS BIGINT) END DESC" in sql


def test_keyset_uses_both_tiebreak_columns() -> None:
    posicion = Posicion(valor="Agencia", desempate=(3090, "Canal digital"))
    sql, _ = compilar(build_pagina_query(pedido(posicion=posicion)))

    assert "(t.id_registro, t.canal_transaccional) > (%(param_1)s, %(param_2)s)" in sql


def test_filters_on_the_result() -> None:
    filtros = FiltrosTransacciones(id_registro=5, nombre="x", estado="y", canal="z", vigencia_canal="No vigente")
    consulta = ConsultaTransacciones(LlamadaFuncion(0, 600, 2025), filtros)
    sql, _ = compilar(build_pagina_query(pedido(consulta=consulta)))

    assert "t.id_registro = %(id_registro_1)s" in sql
    assert "lower(trim(t.nombre_registro)) = lower(" in sql
    assert "lower(trim(t.estado_registro)) = lower(" in sql
    assert "lower(trim(t.canal_transaccional)) = lower(" in sql
    assert "t.vigencia_canal = %(vigencia_canal_1)s" in sql


def test_find_record_uses_the_base_filter() -> None:
    sql, _ = compilar(build_buscar_registro_query(5, "PA-1"))

    assert "FROM cpat.v_registros" in sql
    assert "cpat.v_registros.validado_autoridad = %(validado_autoridad_1)s" in sql
    assert "cpat.v_registros.id = %(id_1)s" in sql
    assert "lower(trim(cpat.v_registros.codigo)) = lower(" in sql


def test_find_institution_combines_conditions() -> None:
    busqueda = BusquedaInstitucion(codigo="a", nombre="b", codigo_del_registro="c")
    sql, _ = compilar(build_buscar_instituciones_query(busqueda))

    assert "lower(trim(cpat.instituciones.codigo)) = lower(" in sql
    assert "lower(trim(cpat.instituciones.descripcion)) = lower(" in sql
    assert "cpat.instituciones.codigo = %(codigo_1)s" in sql
    assert "LIMIT" in sql
