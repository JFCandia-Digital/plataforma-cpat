"""El SQL que arma el repositorio, compilado para Postgres (sin base)."""

from sqlalchemy.dialects import postgresql

from public_api.repositories.preguntas_respuestas import FiltrosPreguntas, build_preguntas_query


def compilar(filtros: FiltrosPreguntas) -> tuple[str, dict[str, object]]:
    compiled = build_preguntas_query(filtros).compile(dialect=postgresql.dialect())  # type: ignore[no-untyped-call]
    return " ".join(str(compiled).split()), dict(compiled.params)


def test_base_query() -> None:
    sql, _ = compilar(FiltrosPreguntas(orden="secuencia", descendente=False))

    assert "FROM cpat.preguntas" in sql
    assert "cpat.preguntas.llave_api IS NOT NULL" in sql
    assert "LIMIT" not in sql
    assert "OFFSET" not in sql
    assert "OVER" not in sql
    assert sql.endswith("ORDER BY cpat.preguntas.secuencia ASC NULLS LAST, cpat.preguntas.id_pregunta")


def test_alternativas_in_the_same_query_and_in_form_order() -> None:
    sql, _ = compilar(FiltrosPreguntas(orden="secuencia", descendente=False))

    assert "json_agg(json_build_object(" in sql
    assert "ORDER BY cpat.alternativas.orden_alternativa ASC NULLS LAST, cpat.alternativas.id_alternativa)" in sql
    assert "cpat.alternativas.id_pregunta = cpat.preguntas.id_pregunta" in sql
    assert "cpat.alternativas.descripcion_api" in sql


def test_descending_sort() -> None:
    sql, _ = compilar(FiltrosPreguntas(orden="llave_api", descendente=True))

    assert sql.endswith("ORDER BY cpat.preguntas.llave_api DESC NULLS LAST, cpat.preguntas.id_pregunta")


def test_filters_are_bind_params() -> None:
    sql, params = compilar(
        FiltrosPreguntas(
            orden="secuencia",
            descendente=False,
            id_pregunta=15,
            llave_api="pago_asociado",
            seccion="identificacion",
            busqueda_api=True,
        )
    )

    assert "cpat.preguntas.id_pregunta = %(id_pregunta_1)s" in sql
    assert "cpat.preguntas.llave_api = %(llave_api_1)s" in sql
    assert "cpat.preguntas.seccion = %(seccion_1)s" in sql
    # true/false salen del código (Sí/No ya validado), no del texto del cliente
    assert "cpat.preguntas.busqueda_api = true" in sql
    assert params["llave_api_1"] == "pago_asociado"


def test_tipo_registro_filter_normalizes_aplicacion() -> None:
    sql, params = compilar(FiltrosPreguntas(orden="secuencia", descendente=False, aplicaciones=["pa_tramite", ""]))

    assert (
        "coalesce(lower(trim(cpat.preguntas.aplicacion)), %(coalesce_2)s::VARCHAR) IN (__[POSTCOMPILE_coalesce_3])"
        in sql
    )
    assert params["coalesce_2"] == ""
    assert params["coalesce_3"] == ["pa_tramite", ""]


def test_malicious_q_is_a_bind_param_with_wildcards_escaped() -> None:
    sql, params = compilar(FiltrosPreguntas(orden="secuencia", descendente=False, q="100%'; DROP TABLE x; --_"))

    assert "cpat.preguntas.pregunta ILIKE %(pregunta_1)s::VARCHAR ESCAPE '\\'" in sql
    assert "DROP" not in sql
    assert params["pregunta_1"] == "%100\\%'; DROP TABLE x; --\\_%"
