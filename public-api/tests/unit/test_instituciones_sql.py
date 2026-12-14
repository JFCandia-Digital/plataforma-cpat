"""El SQL de instituciones, compilado para Postgres (sin base). Se quitan los casts (`::VARCHAR`) para leerlo mejor."""

import re
from typing import Any

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from public_api.repositories.instituciones import (
    FiltrosInstituciones,
    PedidoPagina,
    build_institucion_query,
    build_pagina_query,
    build_total_query,
    build_validador_query,
)
from public_api.repositories.paginacion import Posicion


def compilar(query: sa.Select[Any]) -> tuple[str, dict[str, Any]]:
    compiled = query.compile(dialect=postgresql.dialect())  # type: ignore[no-untyped-call]
    sql = re.sub(r"::[A-Z]+", "", " ".join(str(compiled).split()))
    return sql, dict(compiled.params)


def pedido(**kwargs: Any) -> PedidoPagina:
    valores: dict[str, Any] = {
        "filtros": FiltrosInstituciones(),
        "orden": "codigo",
        "descendente": False,
        "limite": 101,
        "posicion": None,
    }
    valores.update(kwargs)
    return PedidoPagina(**valores)


def test_only_institutions_validated_by_the_authority() -> None:
    sql, params = compilar(build_pagina_query(pedido()))

    assert (
        "WHERE EXISTS (SELECT * FROM cpat.periodos_instituciones WHERE cpat.periodos_instituciones.oae_id = i.id "
        "AND cpat.periodos_instituciones.estado = %(estado_1)s)" in sql
    )
    assert params["estado_1"] == 4


def test_nivel_and_ministerio_are_computed_like_migration_0166() -> None:
    sql, params = compilar(build_pagina_query(pedido()))

    assert (
        "CASE WHEN (lower(i.tipo) IN (__[POSTCOMPILE_lower_1])) THEN %(param_1)s ELSE %(param_2)s END AS nivel" in sql
    )
    assert params["lower_1"] == ["mun", "municipalidad"]
    assert (params["param_1"], params["param_2"]) == ("municipalidad", "nivel_central")
    assert (
        "FROM cpat.instituciones AS i LEFT OUTER JOIN cpat.instituciones AS m ON m.id = CASE WHEN "
        "(i.ministerio_seguimiento ~ %(ministerio_seguimiento_1)s) THEN CAST(i.ministerio_seguimiento AS INTEGER) END"
        in sql
    )
    assert params["ministerio_seguimiento_1"] == "^[0-9]+$"
    assert "nullif(trim(i.sigla), %(nullif_1)s) AS sigla" in sql
    assert params["nullif_1"] == ""
    assert "CASE WHEN (i.vigente IS true) THEN %(param_3)s ELSE %(param_4)s END AS vigencia" in sql
    assert (params["param_3"], params["param_4"]) == ("vigente", "no_vigente")


def test_page_returns_only_the_public_columns_with_stable_order() -> None:
    sql, _ = compilar(build_pagina_query(pedido()))

    select = sql.removeprefix("SELECT ").split(" FROM ", 1)[0]
    assert select == (
        "publicables.id, publicables.codigo, publicables.nombre, publicables.sigla, publicables.nivel, "
        "publicables.codigo_ministerio, publicables.ministerio, publicables.vigencia, "
        "publicables.codigo AS valor_orden"
    )
    assert sql.endswith("ORDER BY publicables.codigo IS NULL, publicables.codigo ASC, publicables.id LIMIT %(param_5)s")
    assert "OFFSET" not in sql


def test_filters_use_bind_params() -> None:
    filtros = FiltrosInstituciones(
        codigo="PE'; DROP", nivel="municipalidad", vigencia="vigente", codigo_ministerio="PE-MIN-1"
    )
    sql, params = compilar(build_pagina_query(pedido(filtros=filtros)))

    assert "lower(trim(publicables.codigo)) = lower(trim(%(trim_1)s))" in sql
    assert "publicables.nivel = %(nivel_1)s" in sql
    assert "publicables.vigencia = %(vigencia_1)s" in sql
    assert "lower(trim(publicables.codigo_ministerio)) = lower(trim(%(trim_2)s))" in sql
    assert params["trim_1"] == "PE'; DROP"
    assert "DROP" not in sql


def test_keyset_condition_uses_bind_params() -> None:
    posicion = Posicion(valor="Agencia'; DROP", desempate=(7,))
    sql, params = compilar(build_pagina_query(pedido(orden="nombre", descendente=True, posicion=posicion)))

    assert "publicables.nombre < %(nombre_1)s" in sql
    assert "publicables.nombre = %(nombre_2)s AND (publicables.id) > (%(param_5)s)" in sql
    assert "OR publicables.nombre IS NULL" in sql
    assert params["nombre_1"] == "Agencia'; DROP"
    assert "DROP" not in sql


def test_total_detail_and_validator() -> None:
    total, _ = compilar(build_total_query(FiltrosInstituciones(nivel="municipalidad")))
    detalle, params_detalle = compilar(build_institucion_query(604))
    validador, _ = compilar(build_validador_query())
    validador_uno, params_uno = compilar(build_validador_query(604))

    assert total.startswith("SELECT count(*) AS count_1 FROM (SELECT i.id")
    assert "publicables.nivel = %(nivel_1)s" in total
    assert detalle.endswith("WHERE publicables.id = %(id_1)s")
    assert params_detalle["id_1"] == 604
    assert "md5(coalesce(CAST(json_agg(json_build_array(publicables.id" in validador
    assert "ORDER BY publicables.id)" in validador
    assert "max(publicables.fecha) AS fecha, count(*) AS cantidad" in validador
    assert "WHERE publicables.id" not in validador
    assert validador_uno.endswith("WHERE publicables.id = %(id_1)s")
    assert params_uno["id_1"] == 604
