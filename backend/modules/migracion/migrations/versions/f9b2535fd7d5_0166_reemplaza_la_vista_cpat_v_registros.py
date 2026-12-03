"""0166_reemplaza la vista cpat.v_registros

Reemplaza cpat.v_registros (la generada por cpat.f_generar_llaves_v_registros(),
con una columna por llave_api) por una vista con una fila por procedimiento con
id, codigo, tipo_procedimiento, id_codificador, institucion, nomina,
fecha_creacion, fecha_actualizacion, vigencia, fecha_fin_vigencia y estado.

Es la fuente de /registros en la API: /registros/{registro_id} corresponde a
id y /instituciones/{codigo_institucion}/registros a institucion.codigo.

Publica los mismos registros que la cpat.v_registros anterior: activo no nulo,
con código y con algún período de la institución en estado 4 (validado por la
autoridad). Como la vista ya viene filtrada, no trae la columna
validado_autoridad.
tipo_procedimiento, institucion, vigencia y estado se llaman y se calculan
igual que en la cpat.v_registros anterior (0164), con dos diferencias en
institucion, pensadas para filtrar: trae además id (el id_institucion), y nivel
vale municipalidad o nivel_central (antes, Municipalidad o Nivel central).
tipo_procedimiento e institucion son json para que sus llaves salgan en el
orden en que se definen.

El DROP VIEW borra el GRANT SELECT ON cpat.v_registros TO cpat_public_api:
hay que volver a darlo después de migrar (ver public-api/docs/base_de_datos.md).

Las fechas van en ISO 8601 con el offset de Chile (2023-11-10T15:39:23-03:00):
la base las guarda sin zona, en hora de Chile, y el offset (-03:00 o -04:00)
depende del horario de verano de esa fecha.

nomina es un objeto JSON con las respuestas del procedimiento agrupadas por
id_pregunta:
- caracterizacion: todas las que no están en los otros grupos. Incluye 11, 35 y
  42, las preguntas Sí/No de marco_normativo, notificaciones e interop.
Las preguntas 16 y 17 (moneda y monto) no se publican.
- notificaciones: 36, 37, 73, 74.
- interop: 43, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 97, 99.
- marco_normativo: 12, 13, 65.

Cada respuesta es una pregunta con la lista de sus alternativas: una sola si la
respuesta es simple, una por cada opción elegida si es de selección múltiple:
    {"id_pregunta": 36, "pregunta": "...",
     "alternativas": [{"id_alternativa": 128, "alternativa": "Etapa de inicio"}, ...]}
alternativa es el texto_libre de metadata sin el sufijo ||id; si viene vacío,
el label de la alternativa (salvo en preguntas de texto, que quedan en null).
En las preguntas de texto (text, text-area, number, date), como nombre o
descripción, id_alternativa es null: su alternativa es solo un marcador.

- caracterizacion es una lista de respuestas ordenada por secuencia de la
  pregunta.
- notificaciones, interop y marco_normativo son listas de bloques
  {"respuestas": [...]}, uno por indice y ordenados por indice (el indice no se
  muestra); dentro de cada bloque, las respuestas van por secuencia de la
  pregunta. El bloque es un objeto, y no una lista, para que agregarle un campo
  sea un cambio compatible.
- Las alternativas van por orden de la alternativa y id de la respuesta.
- Sin respuestas, caracterizacion queda como [] y notificaciones, interop y
  marco_normativo quedan en null, como los bloques de la cpat.v_registros
  anterior.

Para obtener el arreglo:
    SELECT json_agg(v) FROM cpat.v_registros v WHERE ...;

Ejemplo, los procedimientos de una institución:
    SELECT * FROM cpat.v_registros
     WHERE (institucion ->> 'id')::int = 584;

El downgrade deja cpat.v_registros como en la 0164: ejecuta
cpat.f_generar_llaves_v_registros(), que la 0167 elimina y su downgrade
restaura antes de llegar a este.

Revision ID: f9b2535fd7d5
Revises: b037539a2cf6
Create Date: 2026-12-02 10:15:27.000000

"""
import importlib.util
import os

from alembic import op


# revision identifiers, used by Alembic.
revision = "f9b2535fd7d5"
down_revision = "b037539a2cf6"
branch_labels = None
depends_on = None


def _migracion(nombre: str):
    """Carga otra revisión de esta carpeta para reutilizar su definición en el downgrade."""
    ruta = os.path.join(os.path.dirname(__file__), nombre)
    spec = importlib.util.spec_from_file_location(f"_cpat_migracion_{nombre[:12]}", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _fecha_iso_chile(columna: str) -> str:
    """ISO 8601 con el offset de Chile para un timestamp sin zona guardado en hora de Chile."""
    return (
        f"to_char({columna}, 'YYYY-MM-DD\"T\"HH24:MI:SS') || "
        f"to_char({columna} - (({columna} AT TIME ZONE 'America/Santiago') AT TIME ZONE 'UTC'), 'HH24:MI')"
    )


VISTA = f"""
CREATE OR REPLACE VIEW cpat.v_registros AS
SELECT pa.id,
       pa.codigo_procedimiento AS codigo,
       json_build_object(
           'id', pa.tipo_procedimiento,
           'descripcion', CASE pa.tipo_procedimiento
               WHEN 'PA' THEN 'Procedimiento administrativo de función común'
               WHEN 'PT' THEN 'Procedimiento administrativo de función específica'
               WHEN 'TR' THEN 'Otra Tramitación'
           END
       ) AS tipo_procedimiento,
       pa.id_codificador,
       json_build_object(
           'id', pa.id_institucion,  -- filtro de búsqueda por institución
           'codigo', ic.codigo::varchar(50),
           'nombre', ic.descripcion::text,
           -- Valores en snake_case para filtrar: municipalidad o nivel_central
           'nivel', CASE WHEN lower(ic.tipo::text) = ANY (ARRAY['mun', 'municipalidad']) THEN 'municipalidad' ELSE 'nivel_central' END::varchar(50),
           'codigo_ministerio', m.codigo::varchar(50),
           'ministerio', m.descripcion::text
       ) AS institucion,
       json_build_object(
           'caracterizacion', COALESCE(c.caracterizacion, '[]'::json),
           -- Sin respuestas quedan en null, como los bloques de la cpat.v_registros anterior
           'notificaciones',  c.notificaciones,
           'interop',         c.interop,
           'marco_normativo', c.marco_normativo
       ) AS nomina,
       {_fecha_iso_chile("pa.fecha_creacion")} AS fecha_creacion,
       {_fecha_iso_chile("pa.fecha_actualizacion")} AS fecha_actualizacion,
       CASE WHEN pa.estado IN ('Pendiente', 'Completado') AND pa.activo IS TRUE THEN 'Vigente' ELSE 'No Vigente' END AS vigencia,
       {_fecha_iso_chile("pa.fecha_eliminacion")} AS fecha_fin_vigencia,
       pa.estado AS estado
  FROM cpat.procedimiento_administrativo pa
  LEFT JOIN cpat.instituciones ic ON ic.id = pa.id_institucion
  LEFT JOIN cpat.instituciones m
         ON m.id = CASE WHEN ic.ministerio_seguimiento::text ~ '^[0-9]+$' THEN ic.ministerio_seguimiento::integer END
  LEFT JOIN LATERAL (
      WITH filas AS (
          -- Una fila por alternativa respondida, con su grupo y su valor limpio
          SELECT r.id, r.indice, r.id_pregunta, p.pregunta, p.secuencia, a.orden_alternativa,
                 -- En las preguntas de texto la alternativa es solo un marcador (texto-libre): no se publica su id
                 CASE WHEN p.tipo_respuesta_render IN ('text', 'text-area', 'number', 'date')
                      THEN NULL
                      ELSE r.id_alternativa
                 END AS id_alternativa,
                 CASE
                     -- 11, 35 y 42 (las preguntas Sí/No de cada grupo) van a caracterizacion
                     WHEN r.id_pregunta = ANY ('{{43,84,85,86,87,88,89,90,91,92,93,94,95,97,99}}'::int[]) THEN 'interop'
                     WHEN r.id_pregunta = ANY ('{{36,37,73,74}}'::int[])                                  THEN 'notificaciones'
                     WHEN r.id_pregunta = ANY ('{{12,13,65}}'::int[])                                     THEN 'marco_normativo'
                     ELSE 'caracterizacion'
                 END AS grupo,
                 CASE WHEN p.tipo_respuesta_render IN ('text', 'text-area', 'number', 'date')
                      THEN NULLIF(split_part(r.metadata::jsonb ->> 'texto_libre', '||', 1), '')
                      ELSE COALESCE(NULLIF(split_part(r.metadata::jsonb ->> 'texto_libre', '||', 1), ''), a.labels)
                 END AS alternativa
            FROM cpat.respuestas r
            LEFT JOIN cpat.preguntas    p ON p.id_pregunta    = r.id_pregunta
            LEFT JOIN cpat.alternativas a ON a.id_alternativa = r.id_alternativa
           WHERE r.id_procedimiento = pa.id
             AND r.id_pregunta <> ALL ('{{16,17}}'::int[])  -- moneda y monto no se publican
      ),
      por_pregunta AS (
          -- Una fila por pregunta e indice, con la lista de sus alternativas
          SELECT grupo, indice, id_pregunta, min(secuencia) AS secuencia, min(id) AS primer_id,
                 min(pregunta) AS pregunta,
                 json_agg(json_build_object('id_alternativa', id_alternativa, 'alternativa', alternativa)
                          ORDER BY orden_alternativa, id) AS alternativas
            FROM filas
           GROUP BY grupo, indice, id_pregunta
      ),
      por_indice AS (
          -- notificaciones, interop y marco_normativo: un objeto por indice (el indice no se publica).
          -- Es un objeto y no una lista para poder agregarle campos sin romper el contrato.
          SELECT grupo, indice,
                 json_build_object(
                     'respuestas', json_agg(json_build_object('id_pregunta', id_pregunta, 'pregunta', pregunta,
                                                              'alternativas', alternativas)
                                            ORDER BY secuencia, primer_id)
                 ) AS elemento
            FROM por_pregunta
           WHERE grupo <> 'caracterizacion'
           GROUP BY grupo, indice
      )
      SELECT (SELECT json_agg(json_build_object('id_pregunta', id_pregunta, 'pregunta', pregunta,
                                                'alternativas', alternativas)
                              ORDER BY secuencia, indice, primer_id)
                FROM por_pregunta WHERE grupo = 'caracterizacion')                                       AS caracterizacion,
             (SELECT json_agg(elemento ORDER BY indice) FROM por_indice WHERE grupo = 'notificaciones')  AS notificaciones,
             (SELECT json_agg(elemento ORDER BY indice) FROM por_indice WHERE grupo = 'interop')         AS interop,
             (SELECT json_agg(elemento ORDER BY indice) FROM por_indice WHERE grupo = 'marco_normativo') AS marco_normativo
  ) c ON true
 WHERE pa.activo IS NOT NULL
   -- Solo registros publicables, igual que la cpat.v_registros anterior: con código y validados por
   -- la autoridad (algún período de la institución en estado 4)
   AND pa.codigo_procedimiento IS NOT NULL
   AND EXISTS (SELECT 1 FROM cpat.periodos_instituciones pv
                WHERE pv.oae_id = pa.id_institucion AND pv.estado = 4)
"""

COMENTARIO_VISTA = """
COMMENT ON VIEW cpat.v_registros IS
    'Registros publicables (con código y validados por la autoridad) con sus respuestas agrupadas en nomina: '
    'caracterizacion (incluye 11, 35 y 42; sin 16 ni 17), notificaciones (36, 37, 73, 74), '
    'interop (43, 84-95, 97, 99) y marco_normativo (12, 13, 65). '
    'Fechas en ISO 8601 con offset de Chile.'
"""


def upgrade():
    op.execute("DROP VIEW IF EXISTS cpat.v_registros")
    op.execute(VISTA)
    op.execute(COMENTARIO_VISTA)


def downgrade():
    # Vuelve a la vista de la 0164: la función la regenera (DROP + CREATE) y falla si no devuelve 200
    m0164 = _migracion("f2d83ce90c75_0164_actualiza_la_funcion_f_generar_llaves_v_registros.py")
    op.execute(m0164.GENERAR_VISTA)
