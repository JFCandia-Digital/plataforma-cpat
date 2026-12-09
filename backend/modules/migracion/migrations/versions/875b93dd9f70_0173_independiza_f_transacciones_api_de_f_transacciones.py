"""0173_independiza cpat.f_transacciones_api de cpat.f_transacciones

cpat.f_transacciones_api (0170) deja de llamar a cpat.f_transacciones: copia su
consulta y le pone los filtros propios de la API pública. cpat.f_transacciones
no cambia, así que los reportes del backend siguen igual.

Cambios respecto de la 0170:
- Registros: los mismos que publica cpat.v_registros: activo no nulo, con
  código (pa.codigo_procedimiento IS NOT NULL) y de una institución validada
  por la autoridad (algún período en estado 4). Antes salían solo los
  Pendiente y Completado activos, porque así filtra cpat.f_transacciones;
  ahora también salen los Eliminado.
- La búsqueda por id o código de registro también exige código.
- Columna nueva vigencia, antes de estado, con la misma expresión que
  cpat.v_registros (0168): 'vigente' si el registro está Pendiente o
  Completado y activo, 'no_vigente' si no.
- Canales: en los tres modos (registro, institución y nivel) salen los
  declarados en la pregunta 27, como vigente, tengan o no transacciones, y
  los que tienen transacciones en el año sin estar declarados, como
  no_vigente. Antes, por registro o institución salían solo los declarados,
  y por nivel solo los que tenían transacciones. Sigue saliendo una fila por
  registro y canal.
- La institución se une por id y no por código.
- Se elimina la columna estado_transaccion y su cálculo.

Queda igual que en la 0170: la firma, la búsqueda (registro, institución o
nivel), institucion, canal, meses y total.

Como cambia la salida, CREATE OR REPLACE no sirve: se hace DROP + CREATE. El
DROP borra el GRANT EXECUTE del rol de la API pública (cpat_public_api), así
que se vuelve a dar si el rol existe. Donde no existe no se hace nada.

La public-api de la 0170 lee estado_transaccion: hay que actualizarla junto con
esta migración, o /transacciones falla al no encontrar la columna.

El downgrade vuelve a la función de la 0170, con el mismo GRANT.

Revision ID: 875b93dd9f70
Revises: 7d2cfd88a018
Create Date: 2026-12-09 15:38:45.647152

"""
import importlib.util
import os

from alembic import op


# revision identifiers, used by Alembic.
revision = "875b93dd9f70"
down_revision = "7d2cfd88a018"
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

# Cantidad de cada mes: null si no tiene dato o es 'Sin información' (cantidad negativa)
MESES_CANAL = ",\n               ".join(
    f"max(t.cantidad) FILTER (WHERE t.mes = {numero} AND t.cantidad >= 0) AS {mes}"
    for numero, mes in enumerate(MESES, start=1)
)

MESES_JSON = ",\n                   ".join(
    f"json_build_object('mes', '{mes}', 'cantidad', m.{mes}::bigint)" for mes in MESES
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
    vigencia text,
    estado varchar
)
LANGUAGE plpgsql
STABLE
SET plan_cache_mode TO 'force_custom_plan'
AS $function$
#variable_conflict use_column
/*
    Transacciones de un año para la API pública: una fila por registro y canal.

    Parámetros (si vienen varios, manda el registro, luego la institución y luego el nivel):
      _anio               año a consultar (obligatorio)
      _nivel_institucion  'nivel_central' o 'municipalidad': todas las instituciones de ese nivel
      _id_institucion     id de cpat.instituciones: solo esa institución
      _id_registro        id de cpat.procedimiento_administrativo: solo ese registro
      _codigo_registro    código del registro, sin distinguir mayúsculas ni espacios en los extremos

    Ejemplos:
      -- Nivel central
      select * from cpat.f_transacciones_api(2025, 'nivel_central');
      -- Municipalidades
      select * from cpat.f_transacciones_api(2025, 'municipalidad');
      -- Una institución
      select * from cpat.f_transacciones_api(2025, _id_institucion => 441);
      -- Un registro por id
      select * from cpat.f_transacciones_api(2025, _id_registro => 38341);
      -- Un registro por código
      select * from cpat.f_transacciones_api(2025, _codigo_registro => 'PT-MUN00441-00047');
      -- Un registro de una institución: vacío si el registro no es de esa institución
      select * from cpat.f_transacciones_api(2025, _id_institucion => 441, _id_registro => 38341);
      -- Filtros sobre la salida, como los que aplica la API
      select * from cpat.f_transacciones_api(2025, 'nivel_central')
       where canal = 'digital' and vigencia_canal = 'no_vigente' and vigencia = 'vigente';
      -- Sin registro, institución ni nivel: error 22023
      select * from cpat.f_transacciones_api(2025);
*/
DECLARE
    _tipo integer := 0;
    _institucion integer := _id_institucion;
    _registro integer;
    _institucion_del_registro integer;
    _por_inst boolean;
BEGIN
    IF _id_registro IS NOT NULL OR _codigo_registro IS NOT NULL THEN
        SELECT pa.id, pa.id_institucion
          INTO _registro, _institucion_del_registro
          FROM cpat.procedimiento_administrativo pa
         WHERE pa.codigo_procedimiento IS NOT NULL
           AND (_id_registro IS NULL OR pa.id = _id_registro)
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

    -- Como en cpat.f_transacciones: una institución, o todas las del nivel (_tipo 0 o 1)
    _por_inst := coalesce(_institucion > 0, false);

    RETURN QUERY
    WITH inst AS (
        -- Copiado de cpat.f_transacciones, solo con las instituciones validadas por la autoridad
        SELECT ii.id, ii.codigo, ii.descripcion, ii.tipo, ii.ministerio_seguimiento
          FROM cpat.instituciones ii
         WHERE CASE WHEN _por_inst THEN ii.id = _institucion
                    WHEN _tipo = 0  THEN lower(ii.tipo) NOT IN ('mun','municipalidad')
                    ELSE lower(ii.tipo) IN ('mun','municipalidad')
               END
           AND EXISTS (SELECT 1 FROM cpat.periodos_instituciones pv
                        WHERE pv.oae_id = ii.id AND pv.estado = 4)
    ),
    -- Los mismos registros que publica cpat.v_registros: activo no nulo y con código
    reg AS (
        SELECT pa.id, pa.codigo_procedimiento, pa.id_institucion, pa.nombre_proceso_administrativo,
               pa.estado, pa.activo
          FROM cpat.procedimiento_administrativo pa
         WHERE pa.id_institucion IN (SELECT i2.id FROM inst i2)
           AND pa.activo IS NOT NULL
           AND pa.codigo_procedimiento IS NOT NULL
           AND (_registro IS NULL OR pa.id = _registro)
    ),
    -- Una fila por registro y canal: los declarados en la pregunta 27 (vigentes) y los que tienen
    -- transacciones en el año sin estar declarados (no vigentes)
    canales_reg AS (
        SELECT x.id_registro, x.canal_id, bool_or(x.declarado) AS declarado
          FROM (SELECT r.id_procedimiento, c.id, true
                  FROM cpat.respuestas r
                  JOIN cpat.canales c ON c.id_respuesta = r.id_alternativa
                 WHERE r.id_pregunta = 27
                   AND r.id_procedimiento IN (SELECT r2.id FROM reg r2)
                UNION ALL
                SELECT t.id_procedimiento, t.canal, false
                  FROM cpat.transacciones t
                 WHERE t.anio = _anio
                   AND t.id_procedimiento IN (SELECT r2.id FROM reg r2)
               ) x (id_registro, canal_id, declarado)
         GROUP BY x.id_registro, x.canal_id
    ),
    -- Cantidades del año por registro y canal; el total suma solo los meses con dato
    meses_canal AS (
        SELECT t.id_procedimiento, t.canal,
               {MESES_CANAL},
               sum(t.cantidad) FILTER (WHERE t.cantidad >= 0) AS total_anio
          FROM cpat.transacciones t
         WHERE t.anio = _anio AND t.id_procedimiento IN (SELECT r2.id FROM reg r2)
         GROUP BY t.id_procedimiento, t.canal
    )
    SELECT json_build_object(
               'id', i.id,
               'codigo', i.codigo::varchar(50),
               'nombre', i.descripcion::text,
               'nivel', CASE WHEN lower(i.tipo::text) = ANY (ARRAY['mun', 'municipalidad'])
                             THEN 'municipalidad' ELSE 'nivel_central' END::varchar(50),
               'codigo_ministerio', mi.codigo::varchar(50),
               'ministerio', mi.descripcion::text
           ),
           r.id::integer,
           r.codigo_procedimiento::varchar,
           r.nombre_proceso_administrativo::text,
           (CASE c.canal
                WHEN 'Canal digital'    THEN 'digital'
                WHEN 'Canal presencial' THEN 'presencial'
                WHEN 'Canal telefónico' THEN 'telefonico'
           END)::varchar,
           (CASE WHEN cr.declarado THEN 'vigente' ELSE 'no_vigente' END)::varchar,
           json_build_array(
                   {MESES_JSON}
           ),
           m.total_anio::bigint,
           -- Misma expresión que vigencia de cpat.v_registros
           (CASE WHEN r.estado IN ('Pendiente', 'Completado') AND r.activo IS TRUE
                 THEN 'vigente' ELSE 'no_vigente' END)::text,
           r.estado::varchar
      FROM reg r
      JOIN inst i             ON i.id = r.id_institucion
      LEFT JOIN cpat.instituciones mi
             ON mi.id = CASE WHEN i.ministerio_seguimiento::text ~ '^[0-9]+$'
                             THEN i.ministerio_seguimiento::integer END
      JOIN canales_reg cr     ON cr.id_registro = r.id
      JOIN cpat.canales c     ON c.id = cr.canal_id
      LEFT JOIN meses_canal m ON m.id_procedimiento = r.id AND m.canal = cr.canal_id
     ORDER BY i.descripcion ASC, r.nombre_proceso_administrativo ASC, r.id, cr.canal_id;
END;
$function$
"""

COMENTARIO = f"""
COMMENT ON FUNCTION {FIRMA} IS
    'Transacciones para la API pública: una fila por registro y canal (id + canal). Registros como en '
    'cpat.v_registros (activo no nulo, con código y validados por la autoridad) con su vigencia. Canales '
    'declarados en la pregunta 27 (vigente) y con transacciones en el año sin estar declarados (no_vigente). '
    'institucion como en cpat.v_registros, canal y vigencia_canal en snake_case, meses como json '
    '{{mes, cantidad}} y total numérico. '
    'No llama a cpat.f_transacciones: copia su consulta con los filtros de la API.'
"""

# El DROP FUNCTION borra el GRANT EXECUTE: se vuelve a dar al rol de la API pública, si existe
GRANT_API = f"""
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cpat_public_api') THEN
        GRANT EXECUTE ON FUNCTION {FIRMA} TO cpat_public_api;
    END IF;
END
$$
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
    op.execute(GRANT_API)


def downgrade():
    # Vuelve a la función de la 0170, que envuelve a cpat.f_transacciones
    m0170 = _migracion("6b7bc33ec55e_0170_ajusta_total_meses_y_estado_transaccion_en_f_transacciones_api.py")
    op.execute(f"DROP FUNCTION IF EXISTS {FIRMA}")
    op.execute(m0170.FUNCION)
    op.execute(m0170.COMENTARIO)
    op.execute(GRANT_API)
