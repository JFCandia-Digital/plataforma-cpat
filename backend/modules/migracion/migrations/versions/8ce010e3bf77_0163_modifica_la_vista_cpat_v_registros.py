"""0163_modifica la vista cpat.v_registros

Revision ID: 8ce010e3bf77
Revises: 8629ab9d8559
Create Date: 2026-11-25 00:00:00.000000

"""
import importlib.util
import os

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '8ce010e3bf77'
down_revision = '8629ab9d8559'
branch_labels = None
depends_on = None


def _migracion(nombre: str):
    """Carga otra revisión de esta carpeta para reutilizar sus datos en el downgrade."""
    ruta = os.path.join(os.path.dirname(__file__), nombre)
    spec = importlib.util.spec_from_file_location(f"_cpat_migracion_{nombre[:12]}", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def upgrade():
    op.execute("DROP VIEW IF EXISTS cpat.v_registros")
    op.execute(
        """
        CREATE OR REPLACE VIEW cpat.v_registros AS 
        SELECT jsonb_build_object('codigo_ministerio', m.codigo::character varying(50), 'ministerio', 
            m.descripcion::text, 'codigo', ic.codigo::character varying(50), 'nivel',
                CASE
                    WHEN lower(ic.tipo::text) = ANY (ARRAY['mun'::text, 'municipalidad'::text]) 
                    THEN 'Municipalidad'::text
                    ELSE 'Nivel central'::text
                END::character varying(50), 'nombre', ic.descripcion::text) AS institucion,
            'Sí'::character varying(10) AS validado_autoridad,
            pa.id,
            pa.codigo_procedimiento::character varying(50) AS codigo,
            pa.nombre_proceso_administrativo::text AS nombre,
            jsonb_build_object(
                    'id', pa.tipo_procedimiento,
                    'descripcion', CASE pa.tipo_procedimiento
                        WHEN 'PA'::text THEN 'Procedimiento administrativo de función común'::text
                        WHEN 'PT'::text THEN 'Procedimiento administrativo de función específica'::text
                        WHEN 'TR'::text THEN 'Otra Tramitación'::text
                        ELSE NULL::text
                    END)
                AS tipo_procedimiento,
                CASE
                    WHEN pa.digital IS TRUE THEN 'sí'::text
                    ELSE NULL::text
                END::character varying(10) AS soporte_electronico,
            pa.descripcion,
            x.area_responsable,
            x.cargo_responsable,
            x.tipo_inicio,
            x.acto_inicio,
            x.acto_termino,
            x.producto_institucional,
            x.numero_ley,
            x.url_ley,
            x.requiere_otras_fuentes,
            gx.otras_fuentes_normativas,
            x.pago_asociado,
            x.tipo_usuario,
            x.segmento_usuarios,
            x.disponibilidad,
            x.nivel_digitalizacion,
            x.fecha_digitalizacion,
            x.ingreso_solicitudes,
            x.canales_transaccionales,
            x.tipo_expediente,
            x.interesados_acceden_expediente,
            x.caracteristicas_expediente,
            x.url_tramite,
            x.url_ficha_chileatiende,
            x.cantidad_plataformas,
            x.alcance_plataformas,
            x.origen_plataformas,
            x.autenticacion_usuarios,
            x.autenticacion_funcionarios,
            x.firma_electronica,
            x.practica_notificaciones,
            x.etapas_notificaciones AS etapas_notificacion,
                CASE
                    WHEN t.total > 0 THEN 'Sí'::text
                    ELSE NULL::text
                END AS usa_notificador_estado,
            x.requiere_documentos,
            gx.documentos_requeridos,
            x.requiere_documento_notarial,
            x.documento_notarial_nombre,
            x.medio_comunicaciones_oficiales,
            pa.fecha_creacion::text AS fecha_creacion,
            pa.fecha_actualizacion::text AS fecha_actualizacion,
                CASE
                    WHEN (pa.estado::text = ANY (ARRAY['Pendiente'::character varying, 
                    'Completado'::character varying]::text[])) AND pa.activo IS TRUE 
                    THEN 'Vigente'::text
                    ELSE 'No Vigente'::text
                END AS vigencia,
            pa.fecha_eliminacion::text AS fecha_fin_vigencia,
            pa.estado
           FROM cpat.procedimiento_administrativo pa
             LEFT JOIN cpat.instituciones ic ON ic.id = pa.id_institucion
             LEFT JOIN cpat.instituciones m ON m.id =
                CASE
                    WHEN ic.ministerio_seguimiento::text ~ '^[0-9]+$'::text THEN ic.ministerio_seguimiento::integer
                    ELSE NULL::integer
                END
             LEFT JOIN LATERAL ( SELECT (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 4 AND a.id_alternativa IS NOT NULL))[1] AS area_responsable,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 5 AND a.id_alternativa IS NOT NULL))[1] AS cargo_responsable,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 6 AND a.id_alternativa IS NOT NULL))[1] AS tipo_inicio,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 68 AND a.id_alternativa IS NOT NULL))[1] AS acto_inicio,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 69 AND a.id_alternativa IS NOT NULL))[1] AS acto_termino,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 8 AND a.id_alternativa IS NOT NULL))[1] AS producto_institucional,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 9 AND a.id_alternativa IS NOT NULL))[1] AS numero_ley,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 10 AND a.id_alternativa IS NOT NULL))[1] AS url_ley,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 11 AND a.id_alternativa IS NOT NULL))[1] AS requiere_otras_fuentes,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 15 AND a.id_alternativa IS NOT NULL))[1] AS pago_asociado,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 18 AND a.id_alternativa IS NOT NULL))[1] AS tipo_usuario,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 19 AND a.id_alternativa IS NOT NULL))[1] AS segmento_usuarios,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 105 AND a.id_alternativa IS NOT NULL))[1] AS disponibilidad,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 23 AND a.id_alternativa IS NOT NULL))[1] AS nivel_digitalizacion,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 24 AND a.id_alternativa IS NOT NULL))[1] AS fecha_digitalizacion,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 107 AND a.id_alternativa IS NOT NULL))[1] AS ingreso_solicitudes,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 28 AND a.id_alternativa IS NOT NULL))[1] AS tipo_expediente,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 29 AND a.id_alternativa IS NOT NULL))[1] AS interesados_acceden_expediente,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 62 AND a.id_alternativa IS NOT NULL))[1] AS url_tramite,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 72 AND a.id_alternativa IS NOT NULL))[1] AS url_ficha_chileatiende,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 30 AND a.id_alternativa IS NOT NULL))[1] AS cantidad_plataformas,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 32 AND a.id_alternativa IS NOT NULL))[1] AS alcance_plataformas,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 106 AND a.id_alternativa IS NOT NULL))[1] AS autenticacion_funcionarios,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 34 AND a.id_alternativa IS NOT NULL))[1] AS firma_electronica,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 35 AND a.id_alternativa IS NOT NULL))[1] AS practica_notificaciones,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 42 AND a.id_alternativa IS NOT NULL))[1] AS requiere_documentos,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 59 AND a.id_alternativa IS NOT NULL))[1] AS requiere_documento_notarial,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 60 AND a.id_alternativa IS NOT NULL))[1] AS documento_notarial_nombre,
                    (array_agg(
                        CASE
                            WHEN r.id_pregunta = ANY ('{5,9,10,24,30,60,62,68,69,72}'::integer[]) THEN r.texto_libre
                            ELSE a.labels::text
                        END ORDER BY r.id DESC) 
                        FILTER (WHERE r.id_pregunta = 101 AND a.id_alternativa IS NOT NULL))[1] AS medio_comunicaciones_oficiales,
                    jsonb_agg(a.labels ORDER BY r.indice, a.orden_alternativa, r.id) 
                    FILTER (WHERE r.id_pregunta = 27 AND a.id_alternativa IS NOT NULL) AS canales_transaccionales,
                    jsonb_agg(a.labels ORDER BY r.indice, a.orden_alternativa, r.id) 
                    FILTER (WHERE r.id_pregunta = 110 AND a.id_alternativa IS NOT NULL) AS caracteristicas_expediente,
                    jsonb_agg(a.labels ORDER BY r.indice, a.orden_alternativa, r.id) 
                    FILTER (WHERE r.id_pregunta = 100 AND a.id_alternativa IS NOT NULL) AS origen_plataformas,
                    jsonb_agg(a.labels ORDER BY r.indice, a.orden_alternativa, r.id) 
                    FILTER (WHERE r.id_pregunta = 33 AND a.id_alternativa IS NOT NULL) AS autenticacion_usuarios,
                    jsonb_agg(jsonb_build_object('medio', split_part(r.texto_libre, '||'::text, 1), 'etapa',
                        CASE r.id_pregunta
                            WHEN 37 THEN 'Etapa de inicio'::text
                            WHEN 73 THEN 'Etapa de instrucción'::text
                            WHEN 74 THEN 'Etapa de finalización'::text
                            ELSE NULL::text
                        END) ORDER BY r.id) FILTER (WHERE r.id_pregunta = ANY (ARRAY[37, 73, 74])) AS etapas_notificaciones
                   FROM cpat.respuestas r
                     LEFT JOIN cpat.alternativas a ON a.id_alternativa = r.id_alternativa
                  WHERE r.id_procedimiento = pa.id AND (r.id_pregunta = ANY ('{4,5,6,8,9,10,11,15,18,19,23,24,27,28,29,30,32,33,34,35,37,42,59,60,62,68,69,72,73,74,100,101,105,106,107,110}'::integer[]))) x ON true
             LEFT JOIN LATERAL ( SELECT jsonb_agg(g.items ORDER BY g.indice) 
             FILTER (WHERE g.grupo_id = 12) AS otras_fuentes_normativas,
                    jsonb_agg(g.items ORDER BY g.indice) FILTER (WHERE g.grupo_id = 43) AS documentos_requeridos
                   FROM ( SELECT p.grupo_id,
                            r.indice,
                            jsonb_agg(jsonb_build_object(p.llave_api, split_part(r.texto_libre, '||'::text, 1)) 
                            ORDER BY p.secuencia, r.id) AS items
                           FROM cpat.respuestas r
                             JOIN cpat.preguntas p ON p.id_pregunta = r.id_pregunta
                          WHERE r.id_procedimiento = pa.id AND (r.id_pregunta = ANY ('{12,13,43,65,84,85,86,87,88,89,90,91,92,93,94,95,97,99}'::integer[])) 
                          AND (p.grupo_id = ANY ('{12,43}'::integer[])) AND p.llave_api IS NOT NULL
                          GROUP BY p.grupo_id, r.indice) g) gx ON true
             LEFT JOIN ( SELECT pi.id_procedimiento,
                    sum(pi.cantidad_trx) AS total
                   FROM cpat.procedimientos_integraciones pi
                  GROUP BY pi.id_procedimiento) t ON t.id_procedimiento = pa.id
          WHERE pa.activo IS NOT NULL AND pa.codigo_procedimiento IS NOT NULL AND (EXISTS ( SELECT 1
                   FROM cpat.periodos_instituciones pv
                  WHERE pv.oae_id = pa.id_institucion AND pv.estado = 4));
        """
    )


def downgrade():
    # Vuelve a la vista de la 0159 (la 0160-0162 no la tocan)
    m0159 = _migracion("ffafc50cc6a4_0159_publica_las_preguntas_11_y_42_en_v_registros.py")
    op.execute("DROP VIEW IF EXISTS cpat.v_registros")
    op.execute(m0159.VISTA)
    op.execute(m0159.COMENTARIO_VISTA)
