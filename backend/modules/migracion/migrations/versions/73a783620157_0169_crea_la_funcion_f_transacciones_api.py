"""0169_crea la función cpat.f_transacciones_api

Crea cpat.f_transacciones_api: las transacciones de cpat.f_transacciones con la
forma que publica /transacciones en la API pública. La función nueva envuelve
a cpat.f_transacciones, que no cambia (la usan los reportes del backend), así
que los números son los mismos.

Parámetros (se usa el primero que venga, en este orden):
- _id_registro / _codigo_registro: un registro. La función busca su institución
  en cpat.procedimiento_administrativo; si no existe, no devuelve filas. El
  código se compara sin distinguir mayúsculas ni espacios en los extremos. Si
  además viene _id_institucion y no es la del registro, no devuelve filas.
- _id_institucion: una institución.
- _nivel_institucion: municipalidad o nivel_central, todas las instituciones
  de ese nivel.
Sin ninguno, o con un nivel desconocido, lanza un error (SQLSTATE 22023).

Devuelve una fila por registro y canal (la clave es id + canal), solo de
registros validados por la autoridad:
- institucion: json {id, codigo, nombre, nivel, codigo_ministerio, ministerio},
  con el mismo criterio que cpat.v_registros (nivel municipalidad o
  nivel_central).
- estado, id, codigo, nombre: el registro.
- vigencia_canal: vigente o no_vigente.
- canal: digital, presencial o telefonico.
- meses: json con los 12 meses en orden, cada uno
  {mes, cantidad, sin_informacion}. total: json {cantidad, sin_informacion}.
  Un número va en cantidad; 'Sin información' deja cantidad en null y
  sin_informacion en true; sin dato, null y false.
- estado_transaccion: no_informa_transacciones, declara_no_tener_informacion,
  sin_demanda o informa_transacciones.

El downgrade elimina la función.

Revision ID: 73a783620157
Revises: 7def7216718e
Create Date: 2026-12-03 00:00:00.000000

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = "73a783620157"
down_revision = "7def7216718e"
branch_labels = None
depends_on = None

FIRMA = "cpat.f_transacciones_api(integer, character varying, integer, integer, character varying)"

MESES = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)


def _cantidad(valor: str) -> str:
    """cantidad y sin_informacion a partir del texto de cpat.f_transacciones (número, 'Sin información' o NULL)."""
    return (
        f"'cantidad', CASE WHEN {valor} ~ '^[0-9]+$' THEN {valor}::bigint END, "
        f"'sin_informacion', coalesce({valor} = 'Sin información', false)"
    )


MESES_JSON = ",\n                   ".join(
    f"json_build_object('mes', '{mes}', {_cantidad(f't.{mes}')})" for mes in MESES
)

FUNCION = f"""
CREATE FUNCTION cpat.f_transacciones_api(
    _anio integer,
    _nivel_institucion varchar DEFAULT NULL,
    _id_institucion integer DEFAULT NULL,
    _id_registro integer DEFAULT NULL,
    _codigo_registro varchar DEFAULT NULL
)
RETURNS TABLE (
    institucion json,
    estado varchar,
    id integer,
    codigo varchar,
    nombre text,
    vigencia_canal varchar,
    canal varchar,
    meses json,
    total json,
    estado_transaccion varchar
)
LANGUAGE plpgsql
STABLE
AS $function$
#variable_conflict use_column
DECLARE
    _tipo integer := 0;
    _institucion integer := _id_institucion;
    _registro integer;
    _institucion_del_registro integer;
BEGIN
    IF _id_registro IS NOT NULL OR _codigo_registro IS NOT NULL THEN
        SELECT pa.id, pa.id_institucion
          INTO _registro, _institucion_del_registro
          FROM cpat.procedimiento_administrativo pa
         WHERE (_id_registro IS NULL OR pa.id = _id_registro)
           AND (_codigo_registro IS NULL
                OR lower(trim(pa.codigo_procedimiento)) = lower(trim(_codigo_registro)))
         LIMIT 1;
        IF _registro IS NULL
           OR (_id_institucion IS NOT NULL AND _id_institucion IS DISTINCT FROM _institucion_del_registro) THEN
            RETURN;
        END IF;
        _institucion := _institucion_del_registro;
    ELSIF _id_institucion IS NULL THEN
        _institucion := 0;
        _tipo := CASE _nivel_institucion WHEN 'nivel_central' THEN 0 WHEN 'municipalidad' THEN 1 END;
        IF _tipo IS NULL THEN
            RAISE EXCEPTION 'cpat.f_transacciones_api: falta un registro, _id_institucion o _nivel_institucion'
                  USING ERRCODE = '22023',
                        HINT = '_nivel_institucion es municipalidad o nivel_central';
        END IF;
    END IF;

    RETURN QUERY
    SELECT json_build_object(
               'id', i.id,
               'codigo', i.codigo::varchar(50),
               'nombre', i.descripcion::text,
               'nivel', CASE WHEN lower(i.tipo::text) = ANY (ARRAY['mun', 'municipalidad'])
                             THEN 'municipalidad' ELSE 'nivel_central' END::varchar(50),
               'codigo_ministerio', m.codigo::varchar(50),
               'ministerio', m.descripcion::text
           ),
           t.estado_registro::varchar,
           t.id_registro::integer,
           t.codigo_registro::varchar,
           t.nombre_registro::text,
           (CASE t.vigencia_canal
                WHEN 'Vigente'    THEN 'vigente'
                WHEN 'No vigente' THEN 'no_vigente'
           END)::varchar,
           (CASE t.canal_transaccional
                WHEN 'Canal digital'    THEN 'digital'
                WHEN 'Canal presencial' THEN 'presencial'
                WHEN 'Canal telefónico' THEN 'telefonico'
           END)::varchar,
           json_build_array(
                   {MESES_JSON}
           ),
           json_build_object({_cantidad("t.total")}),
           (CASE t.estado_transaccion_id
                WHEN 1 THEN 'no_informa_transacciones'
                WHEN 2 THEN 'declara_no_tener_informacion'
                WHEN 3 THEN 'sin_demanda'
                WHEN 4 THEN 'informa_transacciones'
           END)::varchar
      FROM cpat.f_transacciones(_tipo, _institucion, _anio) t
      -- El código de la institución es único en los datos, pero sin restricción: LIMIT 1 evita duplicar filas
      LEFT JOIN LATERAL (
          SELECT ii.id, ii.codigo, ii.descripcion, ii.tipo, ii.ministerio_seguimiento
            FROM cpat.instituciones ii
           WHERE ii.codigo = t.codigo_institucion
           ORDER BY ii.id
           LIMIT 1
      ) i ON true
      LEFT JOIN cpat.instituciones m
             ON m.id = CASE WHEN i.ministerio_seguimiento::text ~ '^[0-9]+$'
                            THEN i.ministerio_seguimiento::integer END
     WHERE t.validado_autoridad = 'Sí'
       AND (_registro IS NULL OR t.id_registro = _registro);
END;
$function$
"""

COMENTARIO = f"""
COMMENT ON FUNCTION {FIRMA} IS
    'Transacciones para la API pública: una fila por registro y canal (id + canal), solo registros '
    'validados por la autoridad, con institucion como en cpat.v_registros, valores en snake_case y '
    'meses/total como json {{cantidad, sin_informacion}}. Envuelve a cpat.f_transacciones.'
"""


def upgrade():
    op.execute(FUNCION)
    op.execute(COMENTARIO)


def downgrade():
    op.execute(f"DROP FUNCTION IF EXISTS {FIRMA}")
