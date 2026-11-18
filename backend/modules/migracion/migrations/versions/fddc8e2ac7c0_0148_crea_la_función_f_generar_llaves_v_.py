"""0148_crea la función f_generar_llaves_v_registros

Revision ID: fddc8e2ac7c0
Revises: b573dff90af1
Create Date: 2026-11-17 16:35:05.197075

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'fddc8e2ac7c0'
down_revision = 'b573dff90af1'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("DROP FUNCTION IF EXISTS cpat.f_generar_llaves_v_registros();")
    op.execute("""
CREATE OR REPLACE FUNCTION cpat.f_generar_llaves_v_registros()
 RETURNS integer
 LANGUAGE plpgsql
 -- Oculta los NOTICE de DROP ... IF EXISTS cuando no hay nada que borrar
 SET client_min_messages TO 'warning'
AS $function$
DECLARE
    v_simple_ids  text;  -- ids de preguntas de primer nivel
    v_texto_ids   text;  -- subconjunto que se lee desde texto_libre
    v_resp_cols   text;  -- pivote de resp
    v_multi_ids   text;
    v_multi_cols  text;
    v_grupo_ids   text;
    v_grupo_cols  text;
    v_out_cols    text;  -- columnas dinámicas del SELECT final
    v_sql         text;
BEGIN
    -- Postgres trunca los identificadores a 63 caracteres y aquí se agrega el sufijo _json (5)
    IF EXISTS (SELECT 1 FROM cpat.preguntas WHERE length(llave_api) > 58) THEN
        RAISE EXCEPTION 'Hay llave_api de más de 58 caracteres: %',
            (SELECT string_agg(id_pregunta::text, ', ') FROM cpat.preguntas WHERE length(llave_api) > 58);
    END IF;

    DROP TABLE IF EXISTS pg_temp._cols, pg_temp._grupos;

    -- Clasificación de preguntas con llave_api
    CREATE TEMP TABLE _cols ON COMMIT DROP AS
    SELECT p.id_pregunta,
           p.llave_api,
           p.secuencia,
           p.grupo_id,
           CASE WHEN p.grupo_id IS NOT NULL THEN 'grupo'
                WHEN p.tipo_respuesta_render = 'multiple-options' THEN 'multiple'
                ELSE 'simple'
           END AS clase,
           p.tipo_respuesta_render IN ('text', 'text-area', 'number', 'date') AS es_texto
      FROM cpat.preguntas p
     WHERE p.llave_api IS NOT NULL;

    -- Grupos repetibles: la columna JSON se nombra según la pregunta padre de la raíz del grupo
    CREATE TEMP TABLE _grupos ON COMMIT DROP AS
    SELECT g.grupo_id,
           COALESCE(padre.llave_api, 'grupo_' || g.grupo_id) || '_json' AS columna,
           COALESCE(padre.secuencia, raiz.secuencia)                       AS secuencia
      FROM (SELECT DISTINCT grupo_id FROM _cols WHERE clase = 'grupo') g
      JOIN cpat.preguntas raiz       ON raiz.id_pregunta = g.grupo_id
      LEFT JOIN cpat.preguntas padre ON padre.id_pregunta = raiz.id_pregunta_padre;

    SELECT string_agg(id_pregunta::text, ',' ORDER BY id_pregunta),
           string_agg(id_pregunta::text, ',' ORDER BY id_pregunta) FILTER (WHERE es_texto),
           string_agg(format('max(u.valor) FILTER (WHERE u.id_pregunta = %s) AS %I', id_pregunta, llave_api),
                      E',\n            ' ORDER BY secuencia, id_pregunta)
      INTO v_simple_ids, v_texto_ids, v_resp_cols
      FROM _cols WHERE clase = 'simple';

    IF v_simple_ids IS NULL THEN
        RAISE EXCEPTION 'No hay preguntas con llave_api de primer nivel; la vista no se regenera';
    END IF;

    SELECT string_agg(id_pregunta::text, ','),
           string_agg(format('json_agg(a.labels ORDER BY r.indice, a.orden_alternativa, r.id) '
                             'FILTER (WHERE r.id_pregunta = %s) AS %I', id_pregunta, llave_api || '_json'),
                      E',\n            ' ORDER BY secuencia, id_pregunta)
      INTO v_multi_ids, v_multi_cols
      FROM _cols WHERE clase = 'multiple';

    SELECT string_agg(grupo_id::text, ','),
           string_agg(format('(array_agg(g.valor) FILTER (WHERE g.grupo_id = %s))[1] AS %I', grupo_id, columna),
                      E',\n            ' ORDER BY secuencia, grupo_id)
      INTO v_grupo_ids, v_grupo_cols
      FROM _grupos;

    -- Columnas dinámicas del SELECT final, intercalando las columnas calculadas
    -- después de su pregunta ancla (35 = notificaciones).
    SELECT string_agg(expr, E',\n    ' ORDER BY sec, ord, sub)
      INTO v_out_cols
      FROM (
            SELECT secuencia AS sec, 0 AS ord, id_pregunta AS sub, format('r.%I', llave_api) AS expr
              FROM _cols WHERE clase = 'simple'
            UNION ALL
            SELECT secuencia, 0, id_pregunta, format('msj.%I', llave_api || '_json')
              FROM _cols WHERE clase = 'multiple'
            UNION ALL
            SELECT secuencia, 1, grupo_id, format('gpv.%I', columna)
              FROM _grupos
            UNION ALL
            SELECT (SELECT p.secuencia FROM cpat.preguntas p WHERE p.id_pregunta = c.ancla), 2, c.sub, c.expr
              FROM (VALUES
                (35, 1, 'enj.etapas_notificaciones AS etapas_notificaciones_json'),
                (35, 2, $$CASE WHEN t.total > 0 THEN 'Sí' END AS utiliza_notificador$$)
              ) AS c(ancla, sub, expr)
           ) s;

    v_sql := format($view$
CREATE VIEW cpat.v_registros AS
WITH base AS (
    SELECT pa.id,
           pa.codigo_procedimiento,
           pa.nombre_proceso_administrativo,
           pa.tipo_procedimiento,
           pa.id_institucion,
           pa.activo,
           pa.estado,
           pa.descripcion,
           pa.digital,
           pa.fecha_creacion,
           pa.fecha_actualizacion,
           pa.fecha_eliminacion,
           ic.codigo,
           ic.descripcion AS nombre_institucion,
           ic.tipo,
           ic.ministerio_seguimiento
      FROM cpat.procedimiento_administrativo pa
      LEFT JOIN cpat.instituciones ic ON ic.id = pa.id_institucion
     WHERE pa.activo IS NOT NULL
), cierre AS (
    SELECT pi.oae_id AS id_institucion,
           bool_or(pi.estado = 4) AS autoridad
      FROM cpat.periodos_instituciones pi
     WHERE pi.oae_id IN (SELECT id_institucion FROM base)
     GROUP BY pi.oae_id
), ultimas AS (
    -- última respuesta por (procedimiento, pregunta) de primer nivel
    SELECT DISTINCT ON (r.id_procedimiento, r.id_pregunta)
           r.id_procedimiento,
           r.id_pregunta,
           CASE WHEN r.id_pregunta = ANY ('{%s}'::int[]) THEN r.texto_libre ELSE a.labels::text END AS valor
      FROM cpat.respuestas r
      JOIN cpat.alternativas a ON a.id_alternativa = r.id_alternativa
     WHERE r.id_pregunta = ANY ('{%s}'::int[])
       AND r.id_procedimiento IN (SELECT id FROM base)
     ORDER BY r.id_procedimiento, r.id_pregunta, r.id DESC
), resp AS (
    SELECT u.id_procedimiento,
            %s
      FROM ultimas u
     GROUP BY u.id_procedimiento
), trx AS (
    SELECT pi.id_procedimiento, sum(pi.cantidad_trx) AS total
      FROM cpat.procedimientos_integraciones pi
     WHERE pi.id_procedimiento IN (SELECT id FROM base)
     GROUP BY pi.id_procedimiento
), etapas_notif_j AS (
    SELECT r.id_procedimiento,
           json_agg(json_build_object(
               'medio', split_part(r.texto_libre, '||', 1),
               'etapa', CASE r.id_pregunta
                            WHEN 37 THEN 'Etapa de inicio'
                            WHEN 73 THEN 'Etapa de instrucción'
                            WHEN 74 THEN 'Etapa de finalización'
                        END) ORDER BY r.id) AS etapas_notificaciones
      FROM cpat.respuestas r
     WHERE r.id_pregunta = ANY (ARRAY[37, 73, 74]) AND r.id_procedimiento IN (SELECT id FROM base)
     GROUP BY r.id_procedimiento
), grupos AS (
    -- grupos repetibles: claves JSON desde preguntas.llave_api
    SELECT g.id_procedimiento, g.grupo_id, json_agg(g.items ORDER BY g.indice) AS valor
      FROM (SELECT r.id_procedimiento, p.grupo_id, r.indice,
                   json_agg(json_build_object(p.llave_api, split_part(r.texto_libre, '||', 1))
                            ORDER BY p.secuencia, r.id) AS items
              FROM cpat.respuestas r
              JOIN cpat.preguntas p ON p.id_pregunta = r.id_pregunta
             WHERE p.grupo_id = ANY ('{%s}'::int[])
               AND p.llave_api IS NOT NULL
               AND r.id_procedimiento IN (SELECT id FROM base)
             GROUP BY r.id_procedimiento, p.grupo_id, r.indice) g
     GROUP BY g.id_procedimiento, g.grupo_id
), gpv AS (
    SELECT g.id_procedimiento,
            %s
      FROM grupos g
     GROUP BY g.id_procedimiento
), multi_sel_j AS (
    SELECT r.id_procedimiento,
            %s
      FROM cpat.respuestas r
      JOIN cpat.alternativas a ON a.id_alternativa = r.id_alternativa
     WHERE r.id_pregunta = ANY ('{%s}'::int[]) AND r.id_procedimiento IN (SELECT id FROM base)
     GROUP BY r.id_procedimiento
)
SELECT m.codigo::varchar(50) AS codigo_ministerio,
    m.descripcion::text AS ministerio,
    b.codigo::varchar(50) AS codigo_institucion,
    b.nombre_institucion::text AS nombre_institucion,
    CASE WHEN lower(b.tipo::text) = ANY (ARRAY['mun', 'municipalidad']) THEN 'Municipalidad' ELSE 'Nivel central' END::varchar(50) AS tipo_institucion,
    CASE WHEN c.autoridad THEN 'Sí' END::varchar(10) AS validado_autoridad,
    b.id AS id_registro,
    b.codigo_procedimiento::varchar(50) AS codigo_registro,
    b.nombre_proceso_administrativo::text AS nombre_registro,
    CASE b.tipo_procedimiento
        WHEN 'PA' THEN 'Procedimiento administrativo de función común'
        WHEN 'PT' THEN 'Procedimiento administrativo de función específica'
        WHEN 'TR' THEN 'Otra Tramitación'
    END AS tipo_registro,
    CASE WHEN b.digital IS TRUE THEN 'sí' END::varchar(10) AS soporte_electronico,
    b.descripcion AS descripcion_registro,
    %s,
    b.fecha_creacion::text AS fecha_creacion,
    b.fecha_actualizacion::text AS fecha_actualizacion,
    CASE WHEN b.estado IN ('Pendiente', 'Completado') AND b.activo IS TRUE THEN 'Vigente' ELSE 'No Vigente' END AS vigencia,
    b.fecha_eliminacion::text AS fecha_fin_vigencia,
    b.estado AS estado_registro
  FROM base b
  LEFT JOIN cpat.instituciones m
         ON m.id = CASE WHEN b.ministerio_seguimiento::text ~ '^[0-9]+$' THEN b.ministerio_seguimiento::integer END
  LEFT JOIN cierre c        ON c.id_institucion = b.id_institucion
  LEFT JOIN resp r          ON r.id_procedimiento = b.id
  LEFT JOIN trx t           ON t.id_procedimiento = b.id
  LEFT JOIN gpv             ON gpv.id_procedimiento = b.id
  LEFT JOIN multi_sel_j msj ON msj.id_procedimiento = b.id
  LEFT JOIN etapas_notif_j enj ON enj.id_procedimiento = b.id
 ORDER BY b.id
$view$,
        COALESCE(v_texto_ids, ''), v_simple_ids,
        v_resp_cols,
        COALESCE(v_grupo_ids, ''),
        COALESCE(v_grupo_cols, 'NULL::json AS _sin_grupos'),
        COALESCE(v_multi_cols, 'NULL::json AS _sin_multiples'),
        COALESCE(v_multi_ids, ''),
        v_out_cols);

    DROP VIEW IF EXISTS cpat.v_registros;
    EXECUTE v_sql;

    COMMENT ON VIEW cpat.v_registros IS
        'Generada por cpat.f_generar_llaves_v_registros() a partir de cpat.preguntas.llave_api. No editar a mano.';

    RETURN 200;
EXCEPTION WHEN OTHERS THEN
    -- Todo lo hecho dentro del bloque se revierte: la vista anterior queda intacta
    RAISE WARNING 'f_generar_llaves_v_registros falló: % (SQLSTATE %)', SQLERRM, SQLSTATE;
    RETURN 500;
END;
$function$
""")


def downgrade():
    op.execute("DROP FUNCTION IF EXISTS cpat.f_generar_llaves_v_registros();")

