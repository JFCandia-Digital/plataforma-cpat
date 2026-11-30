"""0164_actualiza la función cpat.f_generar_llaves_v_registros

La 0163 cambió cpat.v_registros a mano: la columna tipo (texto) pasó a ser
tipo_procedimiento, un JSON con el código y la descripción del tipo, por ejemplo
{"id": "PA", "descripcion": "Procedimiento administrativo de función común"}.
La función quedó como en la 0159, así que al ejecutarla la vista volvía a
tener tipo.

Cambios:
- cpat.f_generar_llaves_v_registros(): genera tipo_procedimiento igual que la
  0163. El resto de la función queda como en la 0159.
- cpat.v_registros: se regenera ejecutando la función, que además le pone el
  comentario que la 0163 no dejó. La función atrapa sus errores y devuelve 500;
  si no devuelve 200, la migración falla y no cambia nada.

El downgrade devuelve la función de la 0159 y la vista de la 0163.

Revision ID: f2d83ce90c75
Revises: 8ce010e3bf77
Create Date: 2026-11-30 09:18:43.613642

"""
import importlib.util
import os

from alembic import op


# revision identifiers, used by Alembic.
revision = "f2d83ce90c75"
down_revision = "8ce010e3bf77"
branch_labels = None
depends_on = None

FUNCION = r"""
CREATE FUNCTION cpat.f_generar_llaves_v_registros()
 RETURNS integer
 LANGUAGE plpgsql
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
    v_todos_ids   text;  -- preguntas que se leen en el lateral x (simples, múltiples y etapas)
    v_x_cols      text;  -- columnas del lateral x
    v_grupo_miembros text;  -- preguntas miembro de los grupos publicados
    v_gx          text;  -- cuerpo del lateral gx (grupos)
    -- Preguntas de primer nivel que no se publican en la vista, por id (la llave_api puede cambiar):
    -- 63 = ficha_chileatiende (queda url_ficha_chileatiende).
    v_excluidas   int[] := ARRAY[63];
    -- Grupos repetibles que no se publican: 16 = pagos (tipo_moneda, monto). Queda pago_asociado (15).
    v_grupos_excluidos int[] := ARRAY[16];
    -- Columnas JSON de grupos con nombre fijo, por grupo_id; las demás se llaman como la llave_api de la
    -- pregunta padre. Los padres de estos grupos se publican aparte con su Sí/No:
    -- 12 = otras_fuentes_normativas (padre 11, requiere_otras_fuentes) y
    -- 43 = documentos_requeridos (padre 42, requiere_documentos).
    v_nombres_grupo jsonb := '{"12": "otras_fuentes_normativas", "43": "documentos_requeridos"}';
BEGIN
    -- Postgres trunca los identificadores a 63 caracteres
    IF EXISTS (SELECT 1 FROM cpat.preguntas WHERE length(llave_api) > 63) THEN
        RAISE EXCEPTION 'Hay llave_api de más de 63 caracteres: %',
            (SELECT string_agg(id_pregunta::text, ', ') FROM cpat.preguntas WHERE length(llave_api) > 63);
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

    DELETE FROM _cols WHERE clase = 'simple' AND id_pregunta = ANY (v_excluidas);
    DELETE FROM _cols WHERE clase = 'grupo' AND grupo_id = ANY (v_grupos_excluidos);

    -- Grupos repetibles: la columna JSON se nombra como la pregunta padre de la raíz del grupo (sin sufijo),
    -- salvo los que tienen nombre fijo en v_nombres_grupo
    CREATE TEMP TABLE _grupos ON COMMIT DROP AS
    SELECT g.grupo_id,
           COALESCE(v_nombres_grupo ->> g.grupo_id::text, padre.llave_api, 'grupo_' || g.grupo_id) AS columna,
           COALESCE(padre.secuencia, raiz.secuencia)                       AS secuencia
      FROM (SELECT DISTINCT grupo_id FROM _cols WHERE clase = 'grupo') g
      JOIN cpat.preguntas raiz       ON raiz.id_pregunta = g.grupo_id
      LEFT JOIN cpat.preguntas padre ON padre.id_pregunta = raiz.id_pregunta_padre;

    SELECT string_agg(id_pregunta::text, ',' ORDER BY id_pregunta),
           string_agg(id_pregunta::text, ',' ORDER BY id_pregunta) FILTER (WHERE es_texto)
      INTO v_simple_ids, v_texto_ids
      FROM _cols WHERE clase = 'simple';

    IF v_simple_ids IS NULL THEN
        RAISE EXCEPTION 'No hay preguntas con llave_api de primer nivel; la vista no se regenera';
    END IF;

    -- Preguntas de primer nivel: la última respuesta (mayor r.id) que tiene alternativa válida.
    -- Equivale al DISTINCT ON (procedimiento, pregunta) ... ORDER BY r.id DESC con JOIN a alternativas.
    SELECT string_agg(format('(array_agg(CASE WHEN r.id_pregunta = ANY (%L::int[]) THEN r.texto_libre ELSE a.labels::text END '
                             'ORDER BY r.id DESC) FILTER (WHERE r.id_pregunta = %s AND a.id_alternativa IS NOT NULL))[1] AS %I',
                             '{' || COALESCE(v_texto_ids, '') || '}', id_pregunta, llave_api),
                      E',\n               ' ORDER BY secuencia, id_pregunta)
      INTO v_resp_cols
      FROM _cols WHERE clase = 'simple';

    SELECT string_agg(id_pregunta::text, ','),
           string_agg(format('jsonb_agg(a.labels ORDER BY r.indice, a.orden_alternativa, r.id) '
                             'FILTER (WHERE r.id_pregunta = %s AND a.id_alternativa IS NOT NULL) AS %I', id_pregunta, llave_api),
                      E',\n               ' ORDER BY secuencia, id_pregunta)
      INTO v_multi_ids, v_multi_cols
      FROM _cols WHERE clase = 'multiple';

    SELECT string_agg(grupo_id::text, ','),
           string_agg(format('jsonb_agg(g.items ORDER BY g.indice) FILTER (WHERE g.grupo_id = %s) AS %I', grupo_id, columna),
                      E',\n               ' ORDER BY secuencia, grupo_id)
      INTO v_grupo_ids, v_grupo_cols
      FROM _grupos;

    SELECT string_agg(id_pregunta::text, ',' ORDER BY id_pregunta)
      INTO v_grupo_miembros
      FROM _cols WHERE clase = 'grupo';

    SELECT string_agg(id::text, ',' ORDER BY id)
      INTO v_todos_ids
      FROM (SELECT id_pregunta AS id FROM _cols WHERE clase IN ('simple', 'multiple')
            UNION
            SELECT unnest(ARRAY[37, 73, 74])) s;

    -- Lateral x: respuestas de primer nivel, selecciones múltiples y etapas de notificación,
    -- con una sola lectura de las respuestas de cada registro
    v_x_cols := concat_ws(E',\n               ',
        v_resp_cols,
        v_multi_cols,
        'jsonb_agg(jsonb_build_object('
            '''medio'', split_part(r.texto_libre, ''||'', 1), '
            '''etapa'', CASE r.id_pregunta WHEN 37 THEN ''Etapa de inicio'' '
                                         'WHEN 73 THEN ''Etapa de instrucción'' '
                                         'WHEN 74 THEN ''Etapa de finalización'' END) '
            'ORDER BY r.id) FILTER (WHERE r.id_pregunta = ANY (ARRAY[37, 73, 74])) AS etapas_notificaciones');

    -- Lateral gx: grupos repetibles, con claves JSON desde preguntas.llave_api
    IF v_grupo_cols IS NULL THEN
        v_gx := 'SELECT NULL::jsonb AS _sin_grupos';
    ELSE
        v_gx := format($gx$SELECT %s
          FROM (SELECT p.grupo_id, r.indice,
                       jsonb_agg(jsonb_build_object(p.llave_api, split_part(r.texto_libre, '||', 1))
                                 ORDER BY p.secuencia, r.id) AS items
                  FROM cpat.respuestas r
                  JOIN cpat.preguntas p ON p.id_pregunta = r.id_pregunta
                 WHERE r.id_procedimiento = pa.id
                   AND r.id_pregunta = ANY ('{%s}'::int[])
                   AND p.grupo_id = ANY ('{%s}'::int[])
                   AND p.llave_api IS NOT NULL
                 GROUP BY p.grupo_id, r.indice) g$gx$,
            v_grupo_cols, v_grupo_miembros, v_grupo_ids);
    END IF;

    -- Columnas dinámicas del SELECT final, intercalando las columnas calculadas
    -- después de su pregunta ancla (35 = notificaciones).
    SELECT string_agg(expr, E',\n    ' ORDER BY sec, ord, sub)
      INTO v_out_cols
      FROM (
            SELECT secuencia AS sec, 0 AS ord, id_pregunta AS sub, format('x.%I', llave_api) AS expr
              FROM _cols WHERE clase IN ('simple', 'multiple')
            UNION ALL
            SELECT secuencia, 1, grupo_id, format('gx.%I', columna)
              FROM _grupos
            UNION ALL
            SELECT (SELECT p.secuencia FROM cpat.preguntas p WHERE p.id_pregunta = c.ancla), 2, c.sub, c.expr
              FROM (VALUES
                (35, 1, 'x.etapas_notificaciones AS etapas_notificacion'),
                (35, 2, $$CASE WHEN t.total > 0 THEN 'Sí' END AS usa_notificador_estado$$)
              ) AS c(ancla, sub, expr)
           ) s;

    -- Sin CTE ni ORDER BY: los filtros, el orden y el LIMIT del consumidor se aplican antes de
    -- calcular las respuestas (los LATERAL solo corren para las filas que se devuelven).
    v_sql := format($view$
CREATE VIEW cpat.v_registros AS
SELECT jsonb_build_object(
        'codigo_ministerio', m.codigo::varchar(50),
        'ministerio', m.descripcion::text,
        'codigo', ic.codigo::varchar(50),
        'nivel', CASE WHEN lower(ic.tipo::text) = ANY (ARRAY['mun', 'municipalidad']) THEN 'Municipalidad' ELSE 'Nivel central' END::varchar(50),
        'nombre', ic.descripcion::text
    ) AS institucion,
    'Sí'::varchar(10) AS validado_autoridad,
    pa.id AS id,
    pa.codigo_procedimiento::varchar(50) AS codigo,
    pa.nombre_proceso_administrativo::text AS nombre,
    jsonb_build_object(
        'id', pa.tipo_procedimiento,
        'descripcion', CASE pa.tipo_procedimiento
            WHEN 'PA' THEN 'Procedimiento administrativo de función común'
            WHEN 'PT' THEN 'Procedimiento administrativo de función específica'
            WHEN 'TR' THEN 'Otra Tramitación'
        END
    ) AS tipo_procedimiento,
    CASE WHEN pa.digital IS TRUE THEN 'sí' END::varchar(10) AS soporte_electronico,
    pa.descripcion AS descripcion,
    %s,
    pa.fecha_creacion::text AS fecha_creacion,
    pa.fecha_actualizacion::text AS fecha_actualizacion,
    CASE WHEN pa.estado IN ('Pendiente', 'Completado') AND pa.activo IS TRUE THEN 'Vigente' ELSE 'No Vigente' END AS vigencia,
    pa.fecha_eliminacion::text AS fecha_fin_vigencia,
    pa.estado AS estado
  FROM cpat.procedimiento_administrativo pa
  LEFT JOIN cpat.instituciones ic ON ic.id = pa.id_institucion
  LEFT JOIN cpat.instituciones m
         ON m.id = CASE WHEN ic.ministerio_seguimiento::text ~ '^[0-9]+$' THEN ic.ministerio_seguimiento::integer END
  LEFT JOIN LATERAL (
        SELECT %s
          FROM cpat.respuestas r
          LEFT JOIN cpat.alternativas a ON a.id_alternativa = r.id_alternativa
         WHERE r.id_procedimiento = pa.id
           AND r.id_pregunta = ANY ('{%s}'::int[])
  ) x ON true
  LEFT JOIN LATERAL (
        %s
  ) gx ON true
  LEFT JOIN (SELECT pi.id_procedimiento, sum(pi.cantidad_trx) AS total
               FROM cpat.procedimientos_integraciones pi
              GROUP BY pi.id_procedimiento) t ON t.id_procedimiento = pa.id
 WHERE pa.activo IS NOT NULL
   -- Solo registros publicables: con código y validados por la autoridad
   -- (algún período de la institución en estado 4)
   AND pa.codigo_procedimiento IS NOT NULL
   AND EXISTS (SELECT 1 FROM cpat.periodos_instituciones pv
                WHERE pv.oae_id = pa.id_institucion AND pv.estado = 4)
$view$,
        v_out_cols, v_x_cols, v_todos_ids, v_gx);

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
"""

GENERAR_VISTA = """
DO $$
DECLARE
    v_resultado integer := cpat.f_generar_llaves_v_registros();
BEGIN
    IF v_resultado IS DISTINCT FROM 200 THEN
        RAISE EXCEPTION 'cpat.f_generar_llaves_v_registros() devolvió %', v_resultado;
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
    op.execute("DROP FUNCTION IF EXISTS cpat.f_generar_llaves_v_registros()")
    op.execute(FUNCION)
    op.execute(GENERAR_VISTA)


def downgrade():
    # Vuelve a la función de la 0159 y a la vista de la 0163
    m0159 = _migracion("ffafc50cc6a4_0159_publica_las_preguntas_11_y_42_en_v_registros.py")
    op.execute("DROP FUNCTION IF EXISTS cpat.f_generar_llaves_v_registros()")
    op.execute(m0159.FUNCION)
    _migracion("8ce010e3bf77_0163_modifica_la_vista_cpat_v_registros.py").upgrade()
