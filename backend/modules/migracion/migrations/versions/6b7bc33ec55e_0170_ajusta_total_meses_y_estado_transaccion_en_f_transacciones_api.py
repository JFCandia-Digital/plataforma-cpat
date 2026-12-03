"""0170_ajusta total, meses y estado_transaccion en cpat.f_transacciones_api

Cambia la salida de cpat.f_transacciones_api (0169):
- meses: 12 objetos {mes, cantidad}. Se quita la llave sin_informacion:
  cantidad es el número, o null si el mes es 'Sin información' o no tiene
  datos.
- total pasa de json a bigint: el total del año, o null si es
  'Sin información' o no tiene datos.
- estado_transaccion pasa de texto a json {id, estado}, con
  estado_transaccion_id y estado_transaccion de cpat.f_transacciones:
  1 No informa transacciones, 2 Declara no tener información, 3 Sin demanda,
  4 Informa transacciones.

- Las columnas quedan en este orden: institucion, id, codigo, nombre, canal,
  vigencia_canal, meses, total, estado_transaccion, estado.

El resto queda igual que en la 0169: misma firma, misma búsqueda (registro,
institución o nivel), mismos filtros y misma institucion.

Como cambia el tipo de columnas de salida, CREATE OR REPLACE no sirve: se
hace DROP + CREATE. El DROP borra el GRANT EXECUTE que tenga la función (hoy
ningún rol lo tiene: la API todavía no la llama).

El downgrade vuelve a la función de la 0169.

Revision ID: 6b7bc33ec55e
Revises: 73a783620157
Create Date: 2026-12-03 00:00:00.000000

"""
import importlib.util
import os

from alembic import op


# revision identifiers, used by Alembic.
revision = "6b7bc33ec55e"
down_revision = "73a783620157"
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
    """El número del texto de cpat.f_transacciones; null con 'Sin información' o sin dato."""
    return f"CASE WHEN {valor} ~ '^[0-9]+$' THEN {valor}::bigint END"


MESES_JSON = ",\n                   ".join(
    f"json_build_object('mes', '{mes}', 'cantidad', {_cantidad(f't.{mes}')})" for mes in MESES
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
    id integer,
    codigo varchar,
    nombre text,
    canal varchar,
    vigencia_canal varchar,
    meses json,
    total bigint,
    estado_transaccion json,
    estado varchar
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
           t.id_registro::integer,
           t.codigo_registro::varchar,
           t.nombre_registro::text,
           (CASE t.canal_transaccional
                WHEN 'Canal digital'    THEN 'digital'
                WHEN 'Canal presencial' THEN 'presencial'
                WHEN 'Canal telefónico' THEN 'telefonico'
           END)::varchar,
           (CASE t.vigencia_canal
                WHEN 'Vigente'    THEN 'vigente'
                WHEN 'No vigente' THEN 'no_vigente'
           END)::varchar,
           json_build_array(
                   {MESES_JSON}
           ),
           {_cantidad("t.total")},
           json_build_object('id', t.estado_transaccion_id, 'estado', t.estado_transaccion),
           t.estado_registro::varchar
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
    'validados por la autoridad, con institucion como en cpat.v_registros, canal y vigencia_canal en '
    'snake_case, meses como json {{mes, cantidad}}, total numérico y estado_transaccion como json {{id, estado}}. '
    'Envuelve a cpat.f_transacciones.'
"""


def _migracion(nombre: str):
    """Carga otra revisión de esta carpeta para reutilizar su definición en el downgrade."""
    ruta = os.path.join(os.path.dirname(__file__), nombre)
    spec = importlib.util.spec_from_file_location(f"_cpat_migracion_{nombre[:12]}", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def upgrade():
    op.execute(f"DROP FUNCTION IF EXISTS {FIRMA}")
    op.execute(FUNCION)
    op.execute(COMENTARIO)


def downgrade():
    # Vuelve a la función de la 0169
    m0169 = _migracion("73a783620157_0169_crea_la_funcion_f_transacciones_api.py")
    op.execute(f"DROP FUNCTION IF EXISTS {FIRMA}")
    op.execute(m0169.FUNCION)
    op.execute(m0169.COMENTARIO)
