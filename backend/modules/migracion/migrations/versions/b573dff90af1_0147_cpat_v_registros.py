"""0147_cpat.v_registros

Revision ID: b573dff90af1
Revises: 7cdc9d424b6e
Create Date: 2026-11-17 16:33:43.956855

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b573dff90af1'
down_revision = '7cdc9d424b6e'
branch_labels = None
depends_on = None


def upgrade():
        op.execute("""
CREATE OR REPLACE VIEW cpat.v_registros
AS WITH base AS (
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
          WHERE (pi.oae_id IN ( SELECT base.id_institucion
                   FROM base))
          GROUP BY pi.oae_id
        ), ultimas AS (
         SELECT DISTINCT ON (r_1.id_procedimiento, r_1.id_pregunta) r_1.id_procedimiento,
            r_1.id_pregunta,
                CASE
                    WHEN r_1.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r_1.texto_libre
                    ELSE a.labels::text
                END AS valor
           FROM cpat.respuestas r_1
             JOIN cpat.alternativas a ON a.id_alternativa = r_1.id_alternativa
          WHERE (r_1.id_pregunta = ANY ('{4,5,6,8,9,10,11,15,18,19,23,24,28,29,30,32,34,35,42,59,60,62,63,68,69,72,101,105,106,107}'::integer[])) AND (r_1.id_procedimiento IN ( SELECT base.id
                   FROM base))
          ORDER BY r_1.id_procedimiento, r_1.id_pregunta, r_1.id DESC
        ), resp AS (
         SELECT u.id_procedimiento,
            max(u.valor) FILTER (WHERE u.id_pregunta = 4) AS area_responsable,
            max(u.valor) FILTER (WHERE u.id_pregunta = 5) AS cargo_responsable,
            max(u.valor) FILTER (WHERE u.id_pregunta = 6) AS tipo_inicio,
            max(u.valor) FILTER (WHERE u.id_pregunta = 68) AS acto_inicio,
            max(u.valor) FILTER (WHERE u.id_pregunta = 69) AS acto_termino,
            max(u.valor) FILTER (WHERE u.id_pregunta = 8) AS producto_institucional_relacionado,
            max(u.valor) FILTER (WHERE u.id_pregunta = 9) AS numero_ley,
            max(u.valor) FILTER (WHERE u.id_pregunta = 10) AS url_ley,
            max(u.valor) FILTER (WHERE u.id_pregunta = 11) AS otras_fuentes_normativas,
            max(u.valor) FILTER (WHERE u.id_pregunta = 15) AS pago_asociado,
            max(u.valor) FILTER (WHERE u.id_pregunta = 18) AS tipo_usuario,
            max(u.valor) FILTER (WHERE u.id_pregunta = 19) AS segmento_usuarios,
            max(u.valor) FILTER (WHERE u.id_pregunta = 105) AS disponibilidad,
            max(u.valor) FILTER (WHERE u.id_pregunta = 23) AS nivel_digitalizacion,
            max(u.valor) FILTER (WHERE u.id_pregunta = 24) AS fecha_digitalizacion,
            max(u.valor) FILTER (WHERE u.id_pregunta = 107) AS inicio_solicitud,
            max(u.valor) FILTER (WHERE u.id_pregunta = 28) AS tipo_expediente,
            max(u.valor) FILTER (WHERE u.id_pregunta = 29) AS acceso_expediente,
            max(u.valor) FILTER (WHERE u.id_pregunta = 62) AS url_inicio,
            max(u.valor) FILTER (WHERE u.id_pregunta = 63) AS ficha_chileatiende,
            max(u.valor) FILTER (WHERE u.id_pregunta = 72) AS url_ficha_chileatiende,
            max(u.valor) FILTER (WHERE u.id_pregunta = 30) AS numero_plataformas_electronicas,
            max(u.valor) FILTER (WHERE u.id_pregunta = 32) AS alcance_plataformas_electronicas,
            max(u.valor) FILTER (WHERE u.id_pregunta = 106) AS autenticacion_funcionarios,
            max(u.valor) FILTER (WHERE u.id_pregunta = 34) AS firma_electronica,
            max(u.valor) FILTER (WHERE u.id_pregunta = 35) AS notificaciones,
            max(u.valor) FILTER (WHERE u.id_pregunta = 42) AS documentos_requeridos,
            max(u.valor) FILTER (WHERE u.id_pregunta = 59) AS documento_notarial,
            max(u.valor) FILTER (WHERE u.id_pregunta = 60) AS documento_notarial_nombre,
            max(u.valor) FILTER (WHERE u.id_pregunta = 101) AS medio_comunicaciones_oficiales_oae
           FROM ultimas u
          GROUP BY u.id_procedimiento
        ), trx AS (
         SELECT pi.id_procedimiento,
            sum(pi.cantidad_trx) AS total
           FROM cpat.procedimientos_integraciones pi
          WHERE (pi.id_procedimiento IN ( SELECT base.id
                   FROM base))
          GROUP BY pi.id_procedimiento
        ), etapas_notif_j AS (
         SELECT r_1.id_procedimiento,
            json_agg(json_build_object('medio', split_part(r_1.texto_libre, '||'::text, 1), 'etapa',
                CASE r_1.id_pregunta
                    WHEN 37 THEN 'Etapa de inicio'::text
                    WHEN 73 THEN 'Etapa de instrucción'::text
                    WHEN 74 THEN 'Etapa de finalización'::text
                    ELSE NULL::text
                END) ORDER BY r_1.id) AS etapas_notificaciones
           FROM cpat.respuestas r_1
          WHERE (r_1.id_pregunta = ANY (ARRAY[37, 73, 74])) AND (r_1.id_procedimiento IN ( SELECT base.id
                   FROM base))
          GROUP BY r_1.id_procedimiento
        ), grupos AS (
         SELECT g.id_procedimiento,
            g.grupo_id,
            json_agg(g.items ORDER BY g.indice) AS valor
           FROM ( SELECT r_1.id_procedimiento,
                    p.grupo_id,
                    r_1.indice,
                    json_agg(json_build_object(p.llave_api, split_part(r_1.texto_libre, '||'::text, 1)) ORDER BY p.secuencia, r_1.id) AS items
                   FROM cpat.respuestas r_1
                     JOIN cpat.preguntas p ON p.id_pregunta = r_1.id_pregunta
                  WHERE (p.grupo_id = ANY ('{12,16,43}'::integer[])) AND p.llave_api IS NOT NULL AND (r_1.id_procedimiento IN ( SELECT base.id
                           FROM base))
                  GROUP BY r_1.id_procedimiento, p.grupo_id, r_1.indice) g
          GROUP BY g.id_procedimiento, g.grupo_id
        ), gpv AS (
         SELECT g.id_procedimiento,
            (array_agg(g.valor) FILTER (WHERE g.grupo_id = 12))[1] AS otras_fuentes_normativas_json,
            (array_agg(g.valor) FILTER (WHERE g.grupo_id = 16))[1] AS pago_asociado_json,
            (array_agg(g.valor) FILTER (WHERE g.grupo_id = 43))[1] AS documentos_requeridos_json
           FROM grupos g
          GROUP BY g.id_procedimiento
        ), multi_sel_j AS (
         SELECT r_1.id_procedimiento,
            json_agg(a.labels ORDER BY r_1.indice, a.orden_alternativa, r_1.id) FILTER (WHERE r_1.id_pregunta = 27) AS canales_transaccionales_json,
            json_agg(a.labels ORDER BY r_1.indice, a.orden_alternativa, r_1.id) FILTER (WHERE r_1.id_pregunta = 110) AS expediente_electronico_json,
            json_agg(a.labels ORDER BY r_1.indice, a.orden_alternativa, r_1.id) FILTER (WHERE r_1.id_pregunta = 100) AS plataformas_digitalizacion_json,
            json_agg(a.labels ORDER BY r_1.indice, a.orden_alternativa, r_1.id) FILTER (WHERE r_1.id_pregunta = 33) AS autenticacion_json
           FROM cpat.respuestas r_1
             JOIN cpat.alternativas a ON a.id_alternativa = r_1.id_alternativa
          WHERE (r_1.id_pregunta = ANY ('{27,100,33,110}'::integer[])) AND (r_1.id_procedimiento IN ( SELECT base.id
                   FROM base))
          GROUP BY r_1.id_procedimiento
        )
 SELECT m.codigo::character varying(50) AS codigo_ministerio,
    m.descripcion::text AS ministerio,
    b.codigo::character varying(50) AS codigo_institucion,
    b.nombre_institucion::text AS nombre_institucion,
        CASE
            WHEN lower(b.tipo::text) = ANY (ARRAY['mun'::text, 'municipalidad'::text]) THEN 'Municipalidad'::text
            ELSE 'Nivel central'::text
        END::character varying(50) AS tipo_institucion,
        CASE
            WHEN c.autoridad THEN 'Sí'::text
            ELSE NULL::text
        END::character varying(10) AS validado_autoridad,
    b.id AS id_registro,
    b.codigo_procedimiento::character varying(50) AS codigo_registro,
    b.nombre_proceso_administrativo::text AS nombre_registro,
        CASE b.tipo_procedimiento
            WHEN 'PA'::text THEN 'Procedimiento administrativo de función común'::text
            WHEN 'PT'::text THEN 'Procedimiento administrativo de función específica'::text
            WHEN 'TR'::text THEN 'Otra Tramitación'::text
            ELSE NULL::text
        END AS tipo_registro,
        CASE
            WHEN b.digital IS TRUE THEN 'sí'::text
            ELSE NULL::text
        END::character varying(10) AS soporte_electronico,
    b.descripcion AS descripcion_registro,
    r.area_responsable,
    r.cargo_responsable,
    r.tipo_inicio,
    r.acto_inicio,
    r.acto_termino,
    r.producto_institucional_relacionado,
    r.numero_ley,
    r.url_ley,
    r.otras_fuentes_normativas,
    gpv.otras_fuentes_normativas_json,
    r.pago_asociado,
    gpv.pago_asociado_json,
    r.tipo_usuario,
    r.segmento_usuarios,
    r.disponibilidad,
    r.nivel_digitalizacion,
    r.fecha_digitalizacion,
    r.inicio_solicitud,
    msj.canales_transaccionales_json,
    r.tipo_expediente,
    r.acceso_expediente,
    msj.expediente_electronico_json,
    r.url_inicio,
    r.ficha_chileatiende,
    r.url_ficha_chileatiende,
    r.numero_plataformas_electronicas,
    r.alcance_plataformas_electronicas,
    msj.plataformas_digitalizacion_json,
    msj.autenticacion_json,
    r.autenticacion_funcionarios,
    r.firma_electronica,
    r.notificaciones,
    enj.etapas_notificaciones AS etapas_notificaciones_json,
        CASE
            WHEN t.total > 0 THEN 'Sí'::text
            ELSE NULL::text
        END AS utiliza_notificador,
    r.documentos_requeridos,
    gpv.documentos_requeridos_json,
    r.documento_notarial,
    r.documento_notarial_nombre,
    r.medio_comunicaciones_oficiales_oae,
    b.fecha_creacion::text AS fecha_creacion,
    b.fecha_actualizacion::text AS fecha_actualizacion,
        CASE
            WHEN (b.estado::text = ANY (ARRAY['Pendiente'::character varying, 'Completado'::character varying]::text[])) AND b.activo IS TRUE THEN 'Vigente'::text
            ELSE 'No Vigente'::text
        END AS vigencia,
    b.fecha_eliminacion::text AS fecha_fin_vigencia,
    b.estado AS estado_registro
   FROM base b
     LEFT JOIN cpat.instituciones m ON m.id =
        CASE
            WHEN b.ministerio_seguimiento::text ~ '^[0-9]+$'::text THEN b.ministerio_seguimiento::integer
            ELSE NULL::integer
        END
     LEFT JOIN cierre c ON c.id_institucion = b.id_institucion
     LEFT JOIN resp r ON r.id_procedimiento = b.id
     LEFT JOIN trx t ON t.id_procedimiento = b.id
     LEFT JOIN gpv ON gpv.id_procedimiento = b.id
     LEFT JOIN multi_sel_j msj ON msj.id_procedimiento = b.id
     LEFT JOIN etapas_notif_j enj ON enj.id_procedimiento = b.id
  ORDER BY b.id;
    """)


def downgrade():
    op.execute("""DROP VIEW IF EXISTS cpat.v_registros""")
