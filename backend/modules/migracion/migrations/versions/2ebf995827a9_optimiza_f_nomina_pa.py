"""optimiza f_nomina_pa

Reemplaza cpat.f_nomina_pa por una versión basada en conjuntos (sin cursores ni
llamadas por fila a f_detecta_cierre, f_estado_interop y f_estado_notificaciones).
Las preguntas 12, 43 y 109 devuelven sus valores distintos concatenados con ' | '.

Revision ID: 2ebf995827a9
Revises: d1c087e0bd24
Create Date: 2026-11-05 13:57:41.860191

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "2ebf995827a9"
down_revision = "d1c087e0bd24"
branch_labels = None
depends_on = None


def _asegurar_tipo() -> None:
    # El tipo venía del volcado. Alembic no lo creaba: una base vacía lo necesita
    # antes de CREATE FUNCTION ... RETURNS SETOF cpat.t_nomina_pa.
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1
                FROM pg_type t
                JOIN pg_namespace n ON n.oid = t.typnamespace
                WHERE n.nspname = 'cpat' AND t.typname = 't_nomina_pa'
            ) THEN
                CREATE TYPE cpat.t_nomina_pa AS (
                    codigo_ministerio varchar(50),
                    ministerio text,
                    codigo_institucion varchar(50),
                    nombre_institucion text,
                    indicador_transformacion_digital varchar(50),
                    tipo_institucion varchar(50),
                    detalle_tipo_institucion varchar(50),
                    grupo_ltd varchar(50),
                    sigla varchar(20),
                    region varchar(200),
                    tipologia_subdere varchar(50),
                    validado_autoridad varchar(10),
                    validado_ctd varchar(10),
                    clasificacion_bid varchar(10),
                    afecta_ltd varchar(10),
                    seguimiento_ltd text,
                    id_registro int4,
                    codigo_registro varchar(50),
                    nombre_registro text,
                    tipo_registro text,
                    soporte_electronico varchar(10),
                    id_institucion int4,
                    activo bool,
                    estado_registro text,
                    descripcion_registro text,
                    codigo_rnt varchar(50),
                    area_responsable text,
                    cargo_responsable text,
                    tipo_inicio text,
                    acto_inicio text,
                    acto_termino text,
                    producto text,
                    numero_ley text,
                    url_ley text,
                    otras_fuentes varchar(50),
                    tipo_fuentenormativa text,
                    pago_asociado varchar(50),
                    tipo_moneda_monto text,
                    tipo_usuario text,
                    segmento_usuarios text,
                    disponibilidad text,
                    nivel_digitalizacion varchar(50),
                    fecha_digitalizacion text,
                    canal_digital varchar(10),
                    canal_presencial varchar(10),
                    canal_telefonico varchar(10),
                    canal_autoatencion varchar(10),
                    canal_transaccional_digital varchar(10),
                    canal_transaccional_presencial varchar(10),
                    canal_transaccional_telefonico varchar(10),
                    canal_transaccional_autoatencion varchar(10),
                    tipo_expediente varchar(80),
                    acceso_expediente text,
                    url_inicio text,
                    ficha_chileatiende varchar(10),
                    url_ficha_chileatiende text,
                    numero_plataformas_electronicas varchar(10),
                    alcance_plataformas_electronicas text,
                    plataforma_simple_saas varchar(10),
                    plataforma_simple_onpremise varchar(10),
                    plataforma_oae_interno varchar(10),
                    plataforma_oae_externo varchar(10),
                    plataforma_transversales varchar(10),
                    autenticacion_no_utiliza varchar(10),
                    autenticacion_claveunica varchar(10),
                    autenticacion_clave_tributaria varchar(10),
                    autenticacion_mecanismo_propio varchar(10),
                    autenticacion_mecanismo_propio_aprobado varchar(10),
                    autenticacion_no_requiere varchar(10),
                    autenticacion_funcionarios text,
                    firma_electronica text,
                    notificaciones varchar(10),
                    etapa_inicio varchar(10),
                    etapa_instruccion varchar(10),
                    etapa_finalizacion varchar(10),
                    medio_iniciacion text,
                    medio_instruccion text,
                    medio_finalizacion text,
                    medio_comunicaciones text,
                    medio_comunicaciones_personales text,
                    datos_documentos_en_oae varchar(10),
                    datos_documentos_en_oae_medio text,
                    documento_notarial varchar(10),
                    documento_notarial_nombre text,
                    medio_comunicaciones_oficiales_oae text,
                    observaciones text,
                    programa_social_relacionado text,
                    inicio_solicitud text,
                    fecha_creacion text,
                    fecha_actualizacion text,
                    fecha_eliminacion text,
                    estado_interop_id int4,
                    estado_interop text,
                    estado_notificacion_id int4,
                    estado_notificacion text,
                    utiliza_notificador varchar(10),
                    trx_notificacion int4,
                    exp_elect_digi_doc varchar(10),
                    exp_elect_repo_doc varchar(10),
                    exp_elect_meta_doc varchar(10),
                    exp_elect_meta_exp varchar(10),
                    exp_elect_gestor_exp varchar(10),
                    exp_elect_traza_exp varchar(10),
                    exp_elect_no_estd varchar(10),
                    exp_elect_no_info varchar(10)
                );
            END IF;
        END
        $$;
        """
    )


def upgrade():
    _asegurar_tipo()
    op.execute(
        """
CREATE OR REPLACE FUNCTION cpat.f_nomina_pa(text[])
 RETURNS SETOF cpat.t_nomina_pa
 LANGUAGE plpgsql
 STABLE
 SET datestyle = 'ISO, DMY'   -- solo durante la función (formato de fecha_creacion/actualizacion/eliminacion)
 SET plan_cache_mode = force_custom_plan   -- plan por llamada: los filtros cambian mucho el volumen
AS $function$
/*
    Nómina de procedimientos administrativos activos.

    Parámetros (text[]), con precedencia 3 > 2 > 1:
      [1] Nivel: '0' = nivel central, '1' = municipios
      [2] id_institucion
      [3] id_procedimiento

    Ejemplos:
      select * from cpat.f_nomina_pa(array['','','']);      -- general
      select * from cpat.f_nomina_pa(array['0','','']);     -- nivel central
      select * from cpat.f_nomina_pa(array['1','','']);     -- municipal
      select * from cpat.f_nomina_pa(array['','39','']);    -- por institución
      select * from cpat.f_nomina_pa(array['','','3033'])   -- por procedimiento

    Las preguntas 12, 43 y 109 admiten varias respuestas: se devuelven los valores
    distintos concatenados con ' | ', en orden de índice.
*/
DECLARE
    _datos   ALIAS FOR $1;
    _id_proc int;
    _id_inst int;
    _nivel   int;
BEGIN
    IF length(_datos[3]) > 0 AND _datos[3]::int > 0 THEN
        _id_proc := _datos[3]::int;
    ELSIF length(_datos[2]) > 0 THEN
        _id_inst := _datos[2]::int;
    ELSIF length(_datos[1]) > 0 THEN
        _nivel := _datos[1]::int;
    END IF;

    RETURN QUERY
    WITH base AS (
        SELECT pa.id, pa.codigo_procedimiento, pa.nombre_proceso_administrativo, pa.tipo_procedimiento,
               pa.id_institucion, pa.activo, pa.estado, pa.descripcion, pa.codigo_rnt, pa.digital,
               pa.fecha_creacion, pa.fecha_actualizacion, pa.fecha_eliminacion,
               ic.codigo, ic.descripcion AS nombre_institucion, ic.tipo, ic.sigla, ic.grupo_ltd, ic.region,
               ic.tipologia_subdere, ic.indicador_transformacion_digital, ic.afecta_ley_21180,
               ic.seguimiento_ltd, ic.clasificacion_bid, ic.ministerio_seguimiento
          FROM cpat.procedimiento_administrativo pa
          LEFT JOIN cpat.instituciones ic ON ic.id = pa.id_institucion
         WHERE pa.activo = true
           AND (_id_proc IS NULL OR pa.id = _id_proc)
           AND (_id_inst IS NULL OR ic.id = _id_inst)
           AND (_nivel IS NULL
                OR (_nivel = 0 AND lower(ic.tipo) NOT IN ('mun','municipalidad'))
                OR (_nivel <> 0 AND lower(ic.tipo) IN ('mun','municipalidad')))
    ),
    periodo AS (
        SELECT coalesce(
            (SELECT p.id FROM cpat.periodos p WHERE p.fecha_inicio < now() AND p.fecha_fin > now() ORDER BY p.id DESC LIMIT 1),
            (SELECT p.id FROM cpat.periodos p WHERE p.fecha_fin < now() ORDER BY p.id DESC LIMIT 1)) AS id
    ),
    cierre AS (
        SELECT pi.oae_id AS id_institucion,
               bool_or(pi.estado = 4) AS autoridad,
               bool_or(pi.estado = 5 AND pi.periodo_id = (SELECT id FROM periodo)) AS ctd
          FROM cpat.periodos_instituciones pi
         WHERE pi.oae_id IN (SELECT id_institucion FROM base)
         GROUP BY pi.oae_id
    ),
    resp AS (
        SELECT r.id_procedimiento,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 4))[1]   AS area_responsable,
            (array_agg(r.texto_libre ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 5))[1]   AS cargo_responsable,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 6))[1]   AS tipo_inicio,
            (array_agg(r.texto_libre ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 68))[1]  AS acto_inicio,
            (array_agg(r.texto_libre ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 69))[1]  AS acto_termino,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 8))[1]   AS producto,
            (array_agg(r.texto_libre ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 9))[1]   AS numero_ley,
            (array_agg(r.texto_libre ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 10))[1]  AS url_ley,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 11))[1]  AS otras_fuentes,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 15))[1]  AS pago_asociado,
            bool_or(r.id_pregunta = 15 AND r.id_alternativa IN (61,166))                                         AS tiene_pago,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 18))[1]  AS tipo_usuario,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 19))[1]  AS segmento_usuarios,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 105))[1] AS disponibilidad,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 23))[1]  AS nivel_digitalizacion,
            (array_agg(r.texto_libre ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 24))[1]  AS fecha_digitalizacion,
            bool_or(r.id_pregunta = 27 AND r.id_alternativa = 98)   AS ct_digital,
            bool_or(r.id_pregunta = 27 AND r.id_alternativa = 99)   AS ct_presencial,
            bool_or(r.id_pregunta = 27 AND r.id_alternativa = 100)  AS ct_telefonico,
            bool_or(r.id_pregunta = 27 AND r.id_alternativa = 101)  AS ct_autoatencion,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 28))[1]  AS tipo_expediente,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 29))[1]  AS acceso_expediente,
            (array_agg(r.texto_libre ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 62))[1]  AS url_inicio,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 63))[1]  AS ficha_chileatiende,
            (array_agg(r.texto_libre ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 72))[1]  AS url_ficha_chileatiende,
            (array_agg(r.texto_libre ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 30))[1]  AS numero_plataformas,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 32))[1]  AS alcance_plataformas,
            bool_or(r.id_pregunta = 100 AND r.id_alternativa = 241) AS pl_simple_saas,
            bool_or(r.id_pregunta = 100 AND r.id_alternativa = 242) AS pl_simple_onpremise,
            bool_or(r.id_pregunta = 100 AND r.id_alternativa = 243) AS pl_oae_interno,
            bool_or(r.id_pregunta = 100 AND r.id_alternativa = 244) AS pl_oae_externo,
            bool_or(r.id_pregunta = 100 AND r.id_alternativa = 245) AS pl_transversales,
            bool_or(r.id_pregunta = 33 AND r.id_alternativa = 117)  AS au_no_utiliza,
            bool_or(r.id_pregunta = 33 AND r.id_alternativa = 118)  AS au_claveunica,
            bool_or(r.id_pregunta = 33 AND r.id_alternativa = 119)  AS au_clave_tributaria,
            bool_or(r.id_pregunta = 33 AND r.id_alternativa = 120)  AS au_propio,
            bool_or(r.id_pregunta = 33 AND r.id_alternativa = 769)  AS au_propio_aprobado,
            bool_or(r.id_pregunta = 33 AND r.id_alternativa = 770)  AS au_no_requiere,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 106))[1] AS autenticacion_funcionarios,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 34))[1]  AS firma_electronica,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 35))[1]  AS notificaciones,
            bool_or(r.id_pregunta = 36 AND r.id_alternativa = 128)  AS et_inicio,
            bool_or(r.id_pregunta = 36 AND r.id_alternativa = 129)  AS et_instruccion,
            (array_agg(CASE WHEN r.id_alternativa = 130 THEN 'Sí' ELSE '' END ORDER BY p.secuencia DESC, r.id DESC)
                FILTER (WHERE r.id_pregunta = 36 AND r.id_alternativa NOT IN (128,129)))[1]                       AS et_finalizacion,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 37))[1]  AS medio_iniciacion,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 73))[1]  AS medio_instruccion,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 74))[1]  AS medio_finalizacion,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 66))[1]  AS medio_comunicaciones,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 67))[1]  AS medio_comunicaciones_personales,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 42))[1]  AS datos_documentos_en_oae,
            (array_agg(r.texto_libre ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 59))[1]  AS documento_notarial,
            (array_agg(r.texto_libre ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 60))[1]  AS documento_notarial_nombre,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 101))[1] AS medio_comunicaciones_oficiales_oae,
            (array_agg(r.texto_libre ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 61))[1]  AS observaciones,
            (array_agg(a.labels      ORDER BY p.secuencia DESC, r.id DESC) FILTER (WHERE r.id_pregunta = 107))[1] AS inicio_solicitud,
            bool_or(r.id_pregunta = 110 AND r.id_alternativa = 763) AS ex_digi_doc,
            bool_or(r.id_pregunta = 110 AND r.id_alternativa = 764) AS ex_repo_doc,
            bool_or(r.id_pregunta = 110 AND r.id_alternativa = 765) AS ex_meta_doc,
            bool_or(r.id_pregunta = 110 AND r.id_alternativa = 766) AS ex_meta_exp,
            bool_or(r.id_pregunta = 110 AND r.id_alternativa = 767) AS ex_gestor_exp,
            bool_or(r.id_pregunta = 110 AND r.id_alternativa = 768) AS ex_traza_exp,
            bool_or(r.id_pregunta = 110 AND r.id_alternativa = 771) AS ex_no_estd,
            bool_or(r.id_pregunta = 110 AND r.id_alternativa = 772) AS ex_no_info
          FROM cpat.respuestas r
          JOIN cpat.preguntas p    ON p.id_pregunta = r.id_pregunta
          JOIN cpat.alternativas a ON a.id_alternativa = r.id_alternativa
         WHERE r.id_procedimiento IN (SELECT id FROM base)
         GROUP BY r.id_procedimiento
    ),
    -- preguntas con varias respuestas por procedimiento: valores distintos, en orden de índice
    multi AS (
        SELECT x.id_procedimiento,
               string_agg(x.valor, ' | ' ORDER BY x.primer_indice) FILTER (WHERE x.id_pregunta = 12)  AS tipo_fuentenormativa,
               string_agg(x.valor, ' | ' ORDER BY x.primer_indice) FILTER (WHERE x.id_pregunta = 43)  AS datos_documentos_en_oae_medio,
               string_agg(x.valor, ' | ' ORDER BY x.primer_indice) FILTER (WHERE x.id_pregunta = 109) AS programa_social_relacionado
          FROM (
                SELECT r.id_procedimiento, r.id_pregunta,
                       CASE WHEN r.id_pregunta = 12 THEN split_part(r.texto_libre,'||',1) ELSE a.labels END AS valor,
                       min(r.indice) AS primer_indice
                  FROM cpat.respuestas r
                  JOIN cpat.preguntas p    ON p.id_pregunta = r.id_pregunta
                  JOIN cpat.alternativas a ON a.id_alternativa = r.id_alternativa
                 WHERE r.id_pregunta IN (12, 43, 109)
                   AND r.id_procedimiento IN (SELECT id FROM base)
                 GROUP BY 1, 2, 3
               ) x
         GROUP BY x.id_procedimiento
    ),
    moneda AS (
        SELECT r16.id_procedimiento,
               string_agg(concat(split_part(r16.texto_libre,'||',1), ' - ', m17.monto), '   |   ' ORDER BY r16.indice, r16.id) AS tipo_moneda_monto
          FROM cpat.respuestas r16
          LEFT JOIN LATERAL (
                SELECT split_part(r17.texto_libre,'||',1) AS monto
                  FROM cpat.respuestas r17
                 WHERE r17.id_pregunta = 17 AND r17.id_procedimiento = r16.id_procedimiento AND r17.indice = r16.indice
                 ORDER BY r17.id
                 LIMIT 1) m17 ON true
         WHERE r16.id_pregunta = 16 AND r16.id_procedimiento IN (SELECT id FROM base)
         GROUP BY r16.id_procedimiento
    ),
    trx AS (
        SELECT pi.id_procedimiento, sum(pi.cantidad_trx) AS total
          FROM cpat.procedimientos_integraciones pi
         WHERE pi.id_procedimiento IN (SELECT id FROM base)
         GROUP BY pi.id_procedimiento
    ),
    dato42 AS (
        SELECT DISTINCT ON (r.id_procedimiento) r.id_procedimiento, r.id_alternativa
          FROM cpat.respuestas r
         WHERE r.id_pregunta = 42 AND r.id_procedimiento IN (SELECT id FROM base)
         ORDER BY r.id_procedimiento, r.fecha_creacion DESC, r.id DESC
    ),
    docs43 AS (
        SELECT DISTINCT ON (r.id_procedimiento, r.indice) r.id_procedimiento, r.indice, r.id_alternativa AS medio
          FROM cpat.respuestas r
         WHERE r.id_pregunta = 43 AND r.id_procedimiento IN (SELECT id FROM base)
         ORDER BY r.id_procedimiento, r.indice, r.fecha_creacion DESC, r.id DESC
    ),
    int91 AS (
        SELECT DISTINCT ON (r.id_procedimiento, r.indice) r.id_procedimiento, r.indice, r.id_alternativa AS medio_interop
          FROM cpat.respuestas r
         WHERE r.id_pregunta = 91 AND r.id_procedimiento IN (SELECT id FROM base)
         ORDER BY r.id_procedimiento, r.indice, r.fecha_creacion DESC, r.id DESC
    ),
    interop AS (
        SELECT d.id_procedimiento,
               CASE
                 WHEN count(*) = count(*) FILTER (WHERE d.medio = 145 AND i.medio_interop = 213) THEN 4
                 WHEN count(*) FILTER (WHERE d.medio = 145 AND i.medio_interop = 214) > 0
                  AND count(*) = count(*) FILTER (WHERE d.medio = 145)                          THEN 3
                 WHEN count(*) FILTER (WHERE d.medio = 145) > 0
                  AND count(*) > count(*) FILTER (WHERE d.medio = 145)                          THEN 2
                 ELSE 1
               END AS estado
          FROM docs43 d
          JOIN dato42 x ON x.id_procedimiento = d.id_procedimiento AND x.id_alternativa = 140
          LEFT JOIN int91 i ON i.id_procedimiento = d.id_procedimiento AND i.indice = d.indice
         GROUP BY d.id_procedimiento
    ),
    notif AS (
        SELECT r.id_procedimiento,
               CASE
                 WHEN bool_or(r.id_pregunta = 35 AND r.id_alternativa = 126)
                  AND bool_or(r.id_alternativa IN (131,201,202))                           THEN 1
                 WHEN bool_or(r.id_pregunta = 35 AND r.id_alternativa IS DISTINCT FROM 126) THEN 0
                 ELSE 2
               END AS estado
          FROM cpat.respuestas r
         WHERE r.id_pregunta IN (35,37,73,74) AND r.id_procedimiento IN (SELECT id FROM base)
         GROUP BY r.id_procedimiento
    )
    SELECT
        m.codigo::varchar(50)                                                         AS codigo_ministerio,
        m.descripcion::text                                                           AS ministerio,
        b.codigo::varchar(50)                                                         AS codigo_institucion,
        b.nombre_institucion::text                                                    AS nombre_institucion,
        (CASE WHEN b.indicador_transformacion_digital IS TRUE THEN 'Sí' END)::varchar(50) AS indicador_transformacion_digital,
        (CASE WHEN lower(b.tipo) IN ('mun','municipalidad') THEN 'Municipalidad' ELSE 'Nivel central' END)::varchar(50) AS tipo_institucion,
        b.tipo::varchar(50)                                                           AS detalle_tipo_institucion,
        b.grupo_ltd::varchar(50)                                                      AS grupo_ltd,
        b.sigla::varchar(20)                                                          AS sigla,
        b.region::varchar(200)                                                        AS region,
        b.tipologia_subdere::varchar(50)                                              AS tipologia_subdere,
        (CASE WHEN c.autoridad THEN 'Sí' END)::varchar(10)                            AS validado_autoridad,
        (CASE WHEN c.ctd THEN 'Sí' END)::varchar(10)                                  AS validado_ctd,
        (CASE WHEN b.clasificacion_bid IS TRUE THEN 'Sí' END)::varchar(10)            AS clasificacion_bid,
        (CASE b.afecta_ley_21180 WHEN '0' THEN 'No' WHEN '1' THEN 'Sí' END)::varchar(10) AS afecta_ltd,
        (CASE b.seguimiento_ltd
            WHEN '0' THEN 'No'
            WHEN '1' THEN 'Sí'
            WHEN '2' THEN 'Sí, Seguimiento Corfo'
            WHEN '3' THEN 'Sí, Seguimiento Hospitales'
            WHEN '4' THEN 'Sí, Voluntario' END)::text                                AS seguimiento_ltd,
        b.id::int                                                                     AS id_registro,
        b.codigo_procedimiento::varchar(50)                                           AS codigo_registro,
        b.nombre_proceso_administrativo::text                                         AS nombre_registro,
        (CASE b.tipo_procedimiento
            WHEN 'PA' THEN 'Procedimiento administrativo de función común'
            WHEN 'PT' THEN 'Procedimiento administrativo de función específica'
            WHEN 'TR' THEN 'Otra Tramitación' END)::text                             AS tipo_registro,
        (CASE WHEN b.digital IS TRUE THEN 'sí' END)::varchar(10)                      AS soporte_electronico,
        b.id_institucion::int                                                         AS id_institucion,
        b.activo                                                                      AS activo,
        b.estado::text                                                                AS estado_registro,
        b.descripcion::text                                                           AS descripcion_registro,
        b.codigo_rnt::varchar(50)                                                     AS codigo_rnt,
        r.area_responsable::text, r.cargo_responsable::text, r.tipo_inicio::text,
        r.acto_inicio::text, r.acto_termino::text, r.producto::text,
        r.numero_ley::text, r.url_ley::text, r.otras_fuentes::varchar(50),
        mu.tipo_fuentenormativa::text, r.pago_asociado::varchar(50),
        (CASE WHEN r.tiene_pago THEN mo.tipo_moneda_monto END)::text                  AS tipo_moneda_monto,
        r.tipo_usuario::text, r.segmento_usuarios::text, r.disponibilidad::text,
        r.nivel_digitalizacion::varchar(50), r.fecha_digitalizacion::text,
        NULL::varchar(10) AS canal_digital,
        NULL::varchar(10) AS canal_presencial,
        NULL::varchar(10) AS canal_telefonico,
        NULL::varchar(10) AS canal_autoatencion,
        (CASE WHEN r.ct_digital      THEN 'Sí' END)::varchar(10) AS canal_transaccional_digital,
        (CASE WHEN r.ct_presencial   THEN 'Sí' END)::varchar(10) AS canal_transaccional_presencial,
        (CASE WHEN r.ct_telefonico   THEN 'Sí' END)::varchar(10) AS canal_transaccional_telefonico,
        (CASE WHEN r.ct_autoatencion THEN 'Sí' END)::varchar(10) AS canal_transaccional_autoatencion,
        r.tipo_expediente::varchar(80), r.acceso_expediente::text, r.url_inicio::text,
        r.ficha_chileatiende::varchar(10), r.url_ficha_chileatiende::text,
        r.numero_plataformas::varchar(10)  AS numero_plataformas_electronicas,
        r.alcance_plataformas::text        AS alcance_plataformas_electronicas,
        (CASE WHEN r.pl_simple_saas      THEN 'Sí' END)::varchar(10) AS plataforma_simple_saas,
        (CASE WHEN r.pl_simple_onpremise THEN 'Sí' END)::varchar(10) AS plataforma_simple_onpremise,
        (CASE WHEN r.pl_oae_interno      THEN 'Sí' END)::varchar(10) AS plataforma_oae_interno,
        (CASE WHEN r.pl_oae_externo      THEN 'Sí' END)::varchar(10) AS plataforma_oae_externo,
        (CASE WHEN r.pl_transversales    THEN 'Sí' END)::varchar(10) AS plataforma_transversales,
        (CASE WHEN r.au_no_utiliza       THEN 'Sí' END)::varchar(10) AS autenticacion_no_utiliza,
        (CASE WHEN r.au_claveunica       THEN 'Sí' END)::varchar(10) AS autenticacion_claveunica,
        (CASE WHEN r.au_clave_tributaria THEN 'Sí' END)::varchar(10) AS autenticacion_clave_tributaria,
        (CASE WHEN r.au_propio           THEN 'Sí' END)::varchar(10) AS autenticacion_mecanismo_propio,
        (CASE WHEN r.au_propio_aprobado  THEN 'Sí' END)::varchar(10) AS autenticacion_mecanismo_propio_aprobado,
        (CASE WHEN r.au_no_requiere      THEN 'Sí' END)::varchar(10) AS autenticacion_no_requiere,
        r.autenticacion_funcionarios::text, r.firma_electronica::text, r.notificaciones::varchar(10),
        (CASE WHEN r.et_inicio      THEN 'Sí' END)::varchar(10) AS etapa_inicio,
        (CASE WHEN r.et_instruccion THEN 'Sí' END)::varchar(10) AS etapa_instruccion,
        r.et_finalizacion::varchar(10)                          AS etapa_finalizacion,
        r.medio_iniciacion::text, r.medio_instruccion::text, r.medio_finalizacion::text,
        r.medio_comunicaciones::text, r.medio_comunicaciones_personales::text,
        r.datos_documentos_en_oae::varchar(10), mu.datos_documentos_en_oae_medio::text,
        r.documento_notarial::varchar(10), r.documento_notarial_nombre::text,
        r.medio_comunicaciones_oficiales_oae::text, r.observaciones::text,
        mu.programa_social_relacionado::text, r.inicio_solicitud::text,
        (CASE WHEN r.id_procedimiento IS NOT NULL THEN b.fecha_creacion::text END)      AS fecha_creacion,
        (CASE WHEN r.id_procedimiento IS NOT NULL THEN b.fecha_actualizacion::text END) AS fecha_actualizacion,
        (CASE WHEN r.id_procedimiento IS NOT NULL THEN b.fecha_eliminacion::text END)   AS fecha_eliminacion,
        coalesce(io.estado, 1)::int AS estado_interop_id,
        (CASE coalesce(io.estado, 1)
            WHEN 4 THEN 'Interopera electrónicamente a través de la RIE'
            WHEN 3 THEN 'Interopera electrónicamente'
            WHEN 2 THEN 'Interoperabilidad electrónica parcial'
            WHEN 1 THEN 'No interopera electrónicamente' END)::text AS estado_interop,
        coalesce(n.estado, 2)::int AS estado_notificacion_id,
        (CASE coalesce(n.estado, 2)
            WHEN 2 THEN 'Medios electrónicos'
            WHEN 1 THEN 'Medios físicos' END)::text AS estado_notificacion,
        (CASE WHEN t.total > 0 THEN 'Sí' END)::varchar(10) AS utiliza_notificador,
        t.total::int AS trx_notificacion,
        (CASE WHEN r.ex_digi_doc   THEN 'Sí' END)::varchar(10) AS exp_elect_digi_doc,
        (CASE WHEN r.ex_repo_doc   THEN 'Sí' END)::varchar(10) AS exp_elect_repo_doc,
        (CASE WHEN r.ex_meta_doc   THEN 'Sí' END)::varchar(10) AS exp_elect_meta_doc,
        (CASE WHEN r.ex_meta_exp   THEN 'Sí' END)::varchar(10) AS exp_elect_meta_exp,
        (CASE WHEN r.ex_gestor_exp THEN 'Sí' END)::varchar(10) AS exp_elect_gestor_exp,
        (CASE WHEN r.ex_traza_exp  THEN 'Sí' END)::varchar(10) AS exp_elect_traza_exp,
        (CASE WHEN r.ex_no_estd    THEN 'Sí' END)::varchar(10) AS exp_elect_no_estd,
        (CASE WHEN r.ex_no_info    THEN 'Sí' END)::varchar(10) AS exp_elect_no_info
      FROM base b
      LEFT JOIN cpat.instituciones m
             ON m.id = CASE WHEN b.ministerio_seguimiento ~ '^[0-9]+$' THEN b.ministerio_seguimiento::int END
      LEFT JOIN cierre  c  ON c.id_institucion   = b.id_institucion
      LEFT JOIN resp    r  ON r.id_procedimiento = b.id
      LEFT JOIN multi   mu ON mu.id_procedimiento = b.id
      LEFT JOIN moneda  mo ON mo.id_procedimiento = b.id
      LEFT JOIN trx     t  ON t.id_procedimiento  = b.id
      LEFT JOIN interop io ON io.id_procedimiento = b.id
      LEFT JOIN notif   n  ON n.id_procedimiento  = b.id
     ORDER BY b.id;
END;
$function$;
"""
    )

    op.execute(
        """
CREATE OR REPLACE FUNCTION public.f_nomina_pa_res(text[])
 RETURNS SETOF cpat.t_nomina_pa
 LANGUAGE plpgsql
AS $function$
declare
    varReturn cpat.t_nomina_pa;
    _procedimiento RECORD;
    _respuestas RECORD;
    _periodo_actual RECORD;
    _periodo_anterior RECORD;
    _estado_actual RECORD;
    _estado_anterior RECORD;
    _tipo_moneda_monto RECORD;
    _datos alias for $1;
    _inssql varchar := '';
    _ressql varchar := '';
    _perisql varchar := '';
    cursor1 refcursor;
    cursor2 refcursor;
    state text;
    _validado_ctd boolean;
    _validado_autoridad boolean;
    _estado_interop int4;
    _estado_notificacion int4;
    _trx_notificacion int4;
	_ministerio RECORD;

    -- Parametros
    --   1 = Nivel central/Municipios (0/1)
    --   2 = id_institucion
    --   3 = id_procedimiento
    /* Ejemplo de como invocar la función */
    /* ejecucion general */
    -- select * from cpat.f_nomina_pa(array['','','']);
    /* ejecucion nivel central */
    -- select * from cpat.f_nomina_pa(array['0','','']);
    /* ejecucion municipal */
    -- select * from cpat.f_nomina_pa(array['1','','']);
    /* ejecucion por institucion */
    -- select * from cpat.f_nomina_pa(array['','39','']);
    /* ejecucion por procedimiento */
    -- select * from cpat.f_nomina_pa(array['','','3033']);
    /*
	CREATE TYPE cpat.t_nomina_pa AS (
		codigo_ministerio varchar(50),
		ministerio text,
		codigo_institucion varchar(50),
		nombre_institucion text,
		indicador_transformacion_digital varchar(50),
		tipo_institucion varchar(50),
		detalle_tipo_institucion varchar(50),
		grupo_ltd varchar(50),
		sigla varchar(20),
		region varchar(200),
		tipologia_subdere varchar(50),
		validado_autoridad varchar(10),
		validado_ctd varchar(10),
		clasificacion_bid varchar(10),
		afecta_ltd varchar(10),
		seguimiento_ltd text,
		id_registro int4,
		codigo_registro varchar(50),
		nombre_registro text,
		tipo_registro text,
		soporte_electronico varchar(10),
		id_institucion int4,
		activo bool,
		estado_registro text,
		descripcion_registro text,
		codigo_rnt varchar(50),
		area_responsable text,
		cargo_responsable text,
		tipo_inicio text,
		acto_inicio text,
		acto_termino text,
		producto text,
		numero_ley text,
		url_ley text,
		otras_fuentes varchar(50),
		tipo_fuentenormativa text,
		pago_asociado varchar(50),
		tipo_moneda_monto text,
		tipo_usuario text,
		segmento_usuarios text,
		disponibilidad text,
		nivel_digitalizacion varchar(50),
		fecha_digitalizacion text,
		canal_digital varchar(10),
		canal_presencial varchar(10),
		canal_telefonico varchar(10),
		canal_autoatencion varchar(10),
		canal_transaccional_digital varchar(10),
		canal_transaccional_presencial varchar(10),
		canal_transaccional_telefonico varchar(10),
		canal_transaccional_autoatencion varchar(10),
		tipo_expediente varchar(80),
		acceso_expediente text,
		url_inicio text,
		ficha_chileatiende varchar(10),
		url_ficha_chileatiende text,
		numero_plataformas_electronicas varchar(10),
		alcance_plataformas_electronicas text,
		plataforma_simple_saas varchar(10),
		plataforma_simple_onpremise varchar(10),
		plataforma_oae_interno varchar(10),
		plataforma_oae_externo varchar(10),
		plataforma_transversales varchar(10),
		autenticacion_no_utiliza varchar(10),
		autenticacion_claveunica varchar(10),
		autenticacion_clave_tributaria varchar(10),
		autenticacion_mecanismo_propio varchar(10),
		autenticacion_mecanismo_propio_aprobado varchar(10),
		autenticacion_no_requiere varchar(10),
		autenticacion_funcionarios text,
		firma_electronica text,
		notificaciones varchar(10),
		etapa_inicio varchar(10),
		etapa_instruccion varchar(10),
		etapa_finalizacion varchar(10),
		medio_iniciacion text,
		medio_instruccion text,
		medio_finalizacion text,
		medio_comunicaciones text,
		medio_comunicaciones_personales text,
		datos_documentos_en_oae varchar(10),
		datos_documentos_en_oae_medio text,
		documento_notarial varchar(10),
		documento_notarial_nombre text,
		medio_comunicaciones_oficiales_oae text,
		observaciones text,
		programa_social_relacionado text,
		inicio_solicitud text,
		fecha_creacion text,
		fecha_actualizacion text,
		fecha_eliminacion text,
		estado_interop_id int4,
		estado_interop text,
		estado_notificacion_id int4,
		estado_notificacion text,
		utiliza_notificador varchar(10),
		trx_notificacion int4,
		exp_elect_digi_doc varchar(10),
		exp_elect_repo_doc varchar(10),
		exp_elect_meta_doc varchar(10),
		exp_elect_meta_exp varchar(10),
		exp_elect_gestor_exp varchar(10),
		exp_elect_traza_exp varchar(10),
		exp_elect_no_estd varchar(10),
		exp_elect_no_info varchar(10)
	);
    */
    begin
        SET datestyle='ISO, DMY';

        --raise notice 'datos %',_datos[1];
        --raise notice 'datos %',_datos[2];

        _inssql = 'select
                ic.codigo,
                ic.descripcion as nombre_institucion,
                ic.tipo,
                ic.sigla,
                ic.grupo_ltd,
                ic.region,
                ic.tipologia_subdere,
                ic.indicador_transformacion_digital,
				ic.afecta_ley_21180,
				ic.seguimiento_ltd,
				ic.clasificacion_bid,
                pa.id,
                pa.codigo_procedimiento,
                pa.nombre_proceso_administrativo,
                pa.tipo_procedimiento,
                pa.id_institucion,
                pa.activo,
                pa.estado,
                pa.descripcion,
                pa.codigo_rnt,
                pa.digital,
                pa.fecha_creacion,
                pa.fecha_actualizacion,
                pa.fecha_eliminacion,
				ic.ministerio_seguimiento
            from cpat.procedimiento_administrativo pa
            left join cpat.instituciones ic on pa.id_institucion = ic.id
            where pa.activo = true';

        if((length(_datos[3])) > 0 and (_datos[3]::integer > 0)) then
            _inssql = _inssql || ' and pa.id = ' || _datos[3]::integer;
        elsif(length(_datos[2]) > 0) then
            --raise notice 'Reporte de institucion';
            _inssql = _inssql || ' and ic.id = ' || _datos[2]::integer;
        elsif(length(_datos[1]) > 0) then
            --raise notice 'Reporte de admin';
            if(_datos[1]::integer = 0) then
                --raise notice 'Reporte de Nivel Central';
                _inssql = _inssql || ' and LOWER(ic.tipo) not in (''mun'',''municipalidad'')';
            else
                --raise notice 'Reporte de Municipios';
                _inssql = _inssql || ' and LOWER(ic.tipo) in (''mun'',''municipalidad'')';
            end if;
        end if;

        _inssql = _inssql || ' order by pa.id asc';

        --raise notice '_inssql %', _inssql;

        -- Se busca periodo activo o ultimo periodo de actualización cerrado
        if((select count(1) from cpat.periodos p where p.fecha_inicio < now() and p.fecha_fin > now()) = 0) then
            select * from cpat.periodos p where p.fecha_fin < now() order by p.id desc limit 1 into _periodo_actual;
        else
            select * from cpat.periodos p where p.fecha_inicio < now() and p.fecha_fin > now() into _periodo_actual;
        end if;

        select * from cpat.periodos p where p.id < _periodo_actual.id order by id desc limit 1 into _periodo_anterior;

        open cursor1 for execute _inssql;
        fetch cursor1 into _procedimiento;
        while found loop

            varReturn := null;

			IF _procedimiento.ministerio_seguimiento ~ '^[0-9]+$' THEN
				select m.codigo, m.descripcion from cpat.instituciones m where m.id = _procedimiento.ministerio_seguimiento::int into _ministerio;

	        	varReturn.codigo_ministerio := _ministerio.codigo;
	        	varReturn.ministerio := _ministerio.descripcion;
			END IF;

            case
                    -- Tipo de procedimiento
                WHEN _procedimiento.tipo_procedimiento = 'PA' THEN varReturn.tipo_registro := 'Procedimiento administrativo de función común';
                WHEN _procedimiento.tipo_procedimiento = 'PT' THEN varReturn.tipo_registro := 'Procedimiento administrativo de función específica';
                WHEN _procedimiento.tipo_procedimiento = 'TR' THEN varReturn.tipo_registro := 'Otra Tramitación';
                else null;
            end case;

            case
                    -- Soporte electronico
                WHEN _procedimiento.digital is true THEN varReturn.soporte_electronico := 'sí';
                else null;
            end case;

            case
                when _procedimiento.indicador_transformacion_digital is true then varReturn.indicador_transformacion_digital := 'Sí';
                else varReturn.indicador_transformacion_digital := null;
            end case;

            case
                when LOWER(_procedimiento.tipo) in ('mun','municipalidad') then varReturn.tipo_institucion := 'Municipalidad';
                else varReturn.tipo_institucion := 'Nivel central';
            end case;

            select * from cpat.f_detecta_cierre(_procedimiento.id_institucion,2) into _validado_ctd;
            case
                when _validado_ctd is true then varReturn.validado_ctd := 'Sí';
                else varReturn.validado_ctd := null;
            end case;

            select * from cpat.f_detecta_cierre(_procedimiento.id_institucion,3) into _validado_autoridad;
            case
                when _validado_autoridad is true then varReturn.validado_autoridad := 'Sí';
                else varReturn.validado_autoridad := null;
            end case;

            varReturn.codigo_institucion := _procedimiento.codigo;
            varReturn.nombre_institucion := _procedimiento.nombre_institucion;
            varReturn.detalle_tipo_institucion := _procedimiento.tipo;
            varReturn.grupo_ltd := _procedimiento.grupo_ltd;
            varReturn.region := _procedimiento.region;
            varReturn.sigla := _procedimiento.sigla;
            varReturn.tipologia_subdere := _procedimiento.tipologia_subdere;
            varReturn.id_registro := _procedimiento.id;
            varReturn.codigo_registro := _procedimiento.codigo_procedimiento;
            varReturn.nombre_registro := _procedimiento.nombre_proceso_administrativo;
            varReturn.id_institucion := _procedimiento.id_institucion;
            varReturn.activo := _procedimiento.activo;
            varReturn.estado_registro := _procedimiento.estado;
            varReturn.descripcion_registro := _procedimiento.descripcion;
            varReturn.codigo_rnt := _procedimiento.codigo_rnt;

            case
                when _procedimiento.clasificacion_bid is true then varReturn.clasificacion_bid := 'Sí';
                else varReturn.clasificacion_bid := null;
            end case;

            case
                when _procedimiento.afecta_ley_21180 = '0' then varReturn.afecta_ltd := 'No';
                when _procedimiento.afecta_ley_21180 = '1' then varReturn.afecta_ltd := 'Sí';
                else varReturn.afecta_ltd := null;
            end case;

            case
                when _procedimiento.seguimiento_ltd = '0' then varReturn.seguimiento_ltd := 'No';
                when _procedimiento.seguimiento_ltd = '1' then varReturn.seguimiento_ltd := 'Sí';
                when _procedimiento.seguimiento_ltd = '2' then varReturn.seguimiento_ltd := 'Sí, Seguimiento Corfo';
                when _procedimiento.seguimiento_ltd = '3' then varReturn.seguimiento_ltd := 'Sí, Seguimiento Hospitales';
				when _procedimiento.seguimiento_ltd = '4' then varReturn.seguimiento_ltd := 'Sí, Voluntario';
                else varReturn.seguimiento_ltd := null;
            end case;

            select * from cpat.f_estado_interop(_procedimiento.id) into _estado_interop;

            varReturn.estado_interop_id := _estado_interop;
            case
                -- Estado interop
                WHEN _estado_interop = 4 THEN varReturn.estado_interop := 'Interopera electrónicamente a través de la RIE';
                WHEN _estado_interop = 3 THEN varReturn.estado_interop := 'Interopera electrónicamente';
                WHEN _estado_interop = 2 THEN varReturn.estado_interop := 'Interoperabilidad electrónica parcial';
                WHEN _estado_interop = 1 THEN varReturn.estado_interop := 'No interopera electrónicamente';
                else varReturn.estado_interop := null;
            end case;

            select * from cpat.f_estado_notificaciones(_procedimiento.id) into _estado_notificacion;

            varReturn.estado_notificacion_id := _estado_notificacion;
            case
                -- Estado notificación
                WHEN _estado_notificacion = 2 THEN varReturn.estado_notificacion := 'Medios electrónicos';
                WHEN _estado_notificacion = 1 THEN varReturn.estado_notificacion := 'Medios físicos';
                else varReturn.estado_notificacion := null;
            end case;

            select sum(cantidad_trx) from cpat.procedimientos_integraciones where id_procedimiento = _procedimiento.id
            into _trx_notificacion;

            varReturn.trx_notificacion := _trx_notificacion;
            case
                -- Notifica mediante notificador
                WHEN _trx_notificacion > 0 THEN varReturn.utiliza_notificador := 'Sí';
                ELSE varReturn.utiliza_notificador := null;
            end case;

            _ressql = 'select
                r.id_pregunta,
                r.id_alternativa,
                r.id_procedimiento,
                r.texto_libre,
                a.labels
            FROM cpat.respuestas r
            join cpat.preguntas p on r.id_pregunta = p.id_pregunta
            join cpat.alternativas a on r.id_alternativa = a.id_alternativa
            where r.id_procedimiento = '|| _procedimiento.id ||
            ' order by p.secuencia asc';

            open cursor2 for execute _ressql;
            fetch cursor2 into _respuestas;
            while found loop

                -- raise notice 'respuestas: %',_respuestas;

                case
                    -- 4 Área responsable
                    WHEN _respuestas.id_pregunta = 4 THEN varReturn.area_responsable := _respuestas.labels;

                    -- 5 Cargo del o la responsable
                    WHEN _respuestas.id_pregunta = 5 THEN varReturn.cargo_responsable := _respuestas.texto_libre;

                    -- 6 Tipo de inicio
                    WHEN _respuestas.id_pregunta = 6 THEN varReturn.tipo_inicio := _respuestas.labels;

                    -- 68 Acto de inicio
                    WHEN _respuestas.id_pregunta = 68 THEN varReturn.acto_inicio := _respuestas.texto_libre;

                    -- 69 Acto de término
                    WHEN _respuestas.id_pregunta = 69 THEN varReturn.acto_termino := _respuestas.texto_libre;

                    -- 8 Producto institucional relacionado
                    WHEN _respuestas.id_pregunta = 8 THEN varReturn.producto := _respuestas.labels;

                    -- 9 Número Ley
                    WHEN _respuestas.id_pregunta = 9 THEN varReturn.numero_ley := _respuestas.texto_libre;

                    -- 10   URL de la Ley en LeyChile (Biblioteca del Congreso Nacional de Chile)
                    WHEN _respuestas.id_pregunta = 10 THEN varReturn.url_ley := _respuestas.texto_libre;

                    -- 11 Otras fuentes normativas
                    WHEN _respuestas.id_pregunta = 11 THEN varReturn.otras_fuentes := _respuestas.labels;

                    -- 12   Tipo de fuente(s) normativa(s)
                    WHEN _respuestas.id_pregunta = 12 THEN varReturn.tipo_fuentenormativa := split_part(_respuestas.texto_libre,'||',1);

                    -- 15   Pago asociado
                    WHEN _respuestas.id_pregunta = 15 THEN varReturn.pago_asociado := _respuestas.labels;

                    /*
                    -- 16   Tipo de moneda para realizar pago
                    WHEN _respuestas.id_pregunta = 16 THEN varReturn.tipo_moneda := _respuestas.texto_libre;

                    -- 17   Monto a pagar
                    WHEN _respuestas.id_pregunta = 17 THEN varReturn.monto := split_part(_respuestas.texto_libre,'||',1);
                    */
                    -- 18   Tipo de usuario(a)
                    WHEN _respuestas.id_pregunta = 18 THEN varReturn.tipo_usuario := _respuestas.labels;

                    -- 19   Segmento de usuarios(as)
                    WHEN _respuestas.id_pregunta = 19 THEN varReturn.segmento_usuarios := _respuestas.labels;
                    /*
                    -- 20   Relación con el Registro Social de Hogares (RSH) y/o con el Registro de Información Social (RIS) para la selección de sus usuarios
                    WHEN _respuestas.id_pregunta = 20 THEN varReturn.relacion_rsh := _respuestas.texto_libre;
                    */
                    -- 105  Disponibilidad para su realización
                    WHEN _respuestas.id_pregunta = 105 THEN varReturn.disponibilidad := _respuestas.labels;

                    -- 23   Nivel de digitalización
                    WHEN _respuestas.id_pregunta = 23 THEN varReturn.nivel_digitalizacion := _respuestas.labels;
                    -- 24   Fecha de digitalización
                    WHEN _respuestas.id_pregunta = 24 THEN varReturn.fecha_digitalizacion := _respuestas.texto_libre;

                    /*
                    -- 26   Canal(es) disponible(s) de atención
                    WHEN _respuestas.id_pregunta = 26 then
                        case
                            -- 94   Canal digital
                            WHEN _respuestas.id_alternativa = 94 THEN varReturn.canal_digital := 'Sí';
                            -- 95   Canal presencial
                            WHEN _respuestas.id_alternativa = 95 THEN varReturn.canal_presencial := 'Sí';
                            -- 96   Canal telefónico
                            WHEN _respuestas.id_alternativa = 96 THEN varReturn.canal_telefonico := 'Sí';
                            -- 97   Módulos de autoatención
                            WHEN _respuestas.id_alternativa = 97 THEN varReturn.canal_autoatencion := 'Sí';
                            else null;
                        end case;
                    */
                    -- 27   Canal(es) transaccional(es)
                    WHEN _respuestas.id_pregunta = 27 then
                        case
                            -- 98   Canal digital
                            WHEN _respuestas.id_alternativa = 98 THEN varReturn.canal_transaccional_digital := 'Sí';
                            -- 99   Canal presencial
                            WHEN _respuestas.id_alternativa = 99 THEN varReturn.canal_transaccional_presencial := 'Sí';
                            -- 100  Canal telefónico
                            WHEN _respuestas.id_alternativa = 100 THEN varReturn.canal_transaccional_telefonico := 'Sí';
                            -- 101  Módulos de autoatención
                            WHEN _respuestas.id_alternativa = 101 THEN varReturn.canal_transaccional_autoatencion := 'Sí';
                            else null;
                        end case;

                    -- 28   Tipo de expediente
                    WHEN _respuestas.id_pregunta = 28 THEN varReturn.tipo_expediente := _respuestas.labels;

                    -- 29   Acceso al expediente electrónico por parte de los(as) interesados(as)
                    WHEN _respuestas.id_pregunta = 29 THEN varReturn.acceso_expediente := _respuestas.labels;

                    -- 62   URL del inicio
                    WHEN _respuestas.id_pregunta = 62 THEN varReturn.url_inicio := _respuestas.texto_libre;

                    -- 63   Ficha ChileAtiende relacionada
                    WHEN _respuestas.id_pregunta = 63 THEN varReturn.ficha_chileAtiende := _respuestas.labels;

                    -- 72   URL de ficha ChileAtiende
                    WHEN _respuestas.id_pregunta = 72 THEN varReturn.url_ficha_chileAtiende := _respuestas.texto_libre;

                    -- 30   Número de plataformas electrónicas que intervienen en el soporte electrónico
                    WHEN _respuestas.id_pregunta = 30 THEN varReturn.numero_plataformas_electronicas := _respuestas.texto_libre;

                    -- 32   Alcance de las plataformas electrónicas que soportan el registro
                    WHEN _respuestas.id_pregunta = 32 THEN varReturn.alcance_plataformas_electronicas := _respuestas.labels;

                    -- 100  Plataforma o sistema utilizado para la digitalización
                    WHEN _respuestas.id_pregunta = 100 THEN
                        case
                            -- 241  SIMPLE con modalidad Saas (como servicio dispuesto por DGD)
                            WHEN _respuestas.id_alternativa = 241 THEN varReturn.plataforma_simple_saas := 'Sí';
                            -- 242  SIMPLE con modalidad On premise (instalación local o servidores propios)
                            WHEN _respuestas.id_alternativa = 242 THEN varReturn.plataforma_simple_onpremise := 'Sí';
                            -- 243  Plataformas desarrolladas por la misma institución (equipo propio de la institución)
                            WHEN _respuestas.id_alternativa = 243 THEN varReturn.plataforma_oae_interno := 'Sí';
                            -- 244  Plataformas desarrolladas por la misma institución (provisto externamente)
                            WHEN _respuestas.id_alternativa = 244 THEN varReturn.plataforma_oae_externo := 'Sí';
                            -- 245  Plataformas transversales provistas por el Estado
                            WHEN _respuestas.id_alternativa = 245 THEN varReturn.plataforma_transversales := 'Sí';
                            else null;
                        end case;

                    -- 33   Mecanismo de autenticación digital
                    WHEN _respuestas.id_pregunta = 33 then
                        case
                            -- 117  No utiliza mecanismo de autenticación
                            WHEN _respuestas.id_alternativa = 117 THEN varReturn.autenticacion_no_utiliza := 'Sí';
                            -- 118  Utiliza ClaveÚnica
                            WHEN _respuestas.id_alternativa = 118 THEN varReturn.autenticacion_claveunica := 'Sí';
                            -- 119  Utiliza Clave Tributaria
                            WHEN _respuestas.id_alternativa = 119 THEN varReturn.autenticacion_clave_tributaria := 'Sí';
                            -- 120  Utiliza un mecanismo de autenticación propio
                            WHEN _respuestas.id_alternativa = 120 THEN varReturn.autenticacion_mecanismo_propio := 'Sí';
                            -- 769	Utiliza un mecanismo de autenticación propio aprobado por SGD
                            WHEN _respuestas.id_alternativa = 769 THEN
                                varReturn.autenticacion_mecanismo_propio_aprobado := 'Sí';
                            -- 770	No se requiere autenticar digitalmente al usuario (este caso sólo aplica cuando se puede realizar digitalmente la transacción, pero no es obligatorio que un usuario se autentique, como en el caso de algunas denuncias anónimas)
                            WHEN _respuestas.id_alternativa = 770 THEN
                                varReturn.autenticacion_no_requiere := 'Sí';
                                else null;
                            end case;

                    -- 106 Mecanismo de autenticación digital para funcionarios
                    WHEN _respuestas.id_pregunta = 106 THEN varReturn.autenticacion_funcionarios := _respuestas.labels;

                    -- 34 Firma electrónica Avanzada
                    WHEN _respuestas.id_pregunta = 34 THEN varReturn.firma_electronica := _respuestas.labels;

                    -- 35 Notificación(es) practicada(s)
                    WHEN _respuestas.id_pregunta = 35 THEN varReturn.notificaciones := _respuestas.labels;

                    -- 36   Etapa en la que se practica(n) la(s) notificación(es)
                    WHEN _respuestas.id_pregunta = 36 then
                        case
                            -- 128  Etapa de inicio
                            WHEN _respuestas.id_alternativa = 128 THEN varReturn.etapa_inicio := 'Sí';
                            -- 129  Etapa de instrucción
                            WHEN _respuestas.id_alternativa = 129 THEN varReturn.etapa_instruccion := 'Sí';
                            -- 130  Etapa de finalización
                            WHEN _respuestas.id_alternativa = 130 THEN varReturn.etapa_finalizacion := 'Sí';
                            else varReturn.etapa_finalizacion := '';
                        end case;

                    -- 37   Medio utilizado para notificar en la etapa de iniciación
                    WHEN _respuestas.id_pregunta = 37 THEN varReturn.medio_iniciacion := _respuestas.labels;

                    -- 73   Medio utilizado para notificar en la etapa de instrucción
                    WHEN _respuestas.id_pregunta = 73 THEN varReturn.medio_instruccion := _respuestas.labels;

                    -- 74   Medio utilizado para notificar en la etapa de finalización
                    WHEN _respuestas.id_pregunta = 74 THEN varReturn.medio_finalizacion := _respuestas.labels;

                    -- 66   Medio utilizado para enviar comunicaciones
                    WHEN _respuestas.id_pregunta = 66 THEN varReturn.medio_comunicaciones := _respuestas.labels;

                    -- 67   Medio utilizado para enviar comunicaciones personales o de seguimiento
                    WHEN _respuestas.id_pregunta = 67 THEN varReturn.medio_comunicaciones_personales := _respuestas.labels;

                    -- 42   Dato, documentos(certificados) y/o expedientes en poder de otros órganos de la Administración del Estado
                    WHEN _respuestas.id_pregunta = 42 THEN varReturn.datos_documentos_en_oae := _respuestas.labels;

                    -- 43   Medio utilizado para obtener el dato, documento (certificado) y/o expediente
                    WHEN _respuestas.id_pregunta = 43 THEN varReturn.datos_documentos_en_oae_medio := _respuestas.labels;

                    -- 59   Documento(s) notarial(es)
                    WHEN _respuestas.id_pregunta = 59 THEN varReturn.documento_notarial := _respuestas.texto_libre;

                    -- 60   Nombre del documento notarial relacionado
                    WHEN _respuestas.id_pregunta = 60 THEN varReturn.documento_notarial_nombre := _respuestas.texto_libre;

                    -- 101  Medio utilizado para enviar comunicaciones oficiales entre órganos de la Administración del Estado
                    WHEN _respuestas.id_pregunta = 101 THEN varReturn.medio_comunicaciones_oficiales_oae := _respuestas.labels;

                    -- 61   Opcionalmente se puede dejar cualquier información considerada relevante sobre este registro
                    WHEN _respuestas.id_pregunta = 61 THEN varReturn.observaciones := _respuestas.texto_libre;

                    -- 109  Programa social relacionado
                    WHEN _respuestas.id_pregunta = 109 THEN varReturn.programa_social_relacionado := _respuestas.labels;

                    -- 107  Inicio de solicitud
                    WHEN _respuestas.id_pregunta = 107 THEN varReturn.inicio_solicitud := _respuestas.labels;

                    -- 110 Área responsable
                    WHEN _respuestas.id_pregunta = 110 then
                        case
                            -- 763	Cuenta con el protocolo de digitalización de documentos físicos
                            WHEN _respuestas.id_alternativa = 763 THEN
                                varReturn.exp_elect_digi_doc := 'Sí';
                            -- 764	Cuenta con un repositorio documental estandarizado
                            WHEN _respuestas.id_alternativa = 764 THEN
                                varReturn.exp_elect_repo_doc := 'Sí';
                            -- 765	Cuenta con metadatos para los documentos electrónicos
                            WHEN _respuestas.id_alternativa = 765 THEN
                                varReturn.exp_elect_meta_doc := 'Sí';
                            -- 766	Cuenta con metadatos para los expedientes electrónicos
                            WHEN _respuestas.id_alternativa = 766 THEN
                                varReturn.exp_elect_meta_exp := 'Sí';
                            -- 767	Cuenta con un gestor de expedientes habilitado
                            WHEN _respuestas.id_alternativa = 767 THEN
                                varReturn.exp_elect_gestor_exp := 'Sí';
                            -- 768	Cuenta con registro de trazabilidad del expediente electrónico
                            WHEN _respuestas.id_alternativa = 768 THEN
                                varReturn.exp_elect_traza_exp := 'Sí';
							-- 771	No cuento con estos estándares
							WHEN _respuestas.id_alternativa = 771 THEN
                                varReturn.exp_elect_no_estd := 'Sí';
							-- 772	No tengo información, el expediente electrónico es dispuesto por una plataforma transversal del Estado
							WHEN _respuestas.id_alternativa = 772 THEN
                                varReturn.exp_elect_no_info := 'Sí';
                            else null;
                        end case;

                    ELSE null;
                end case;


                -- 15   Pago asociado
                IF _respuestas.id_pregunta = 15 THEN
                    --166   En algunos casos
                    --62    No
                    --61    Sí
                    --_tipo_moneda_monto := null;
                    IF _respuestas.id_alternativa in (61,166) THEN

                        select array_to_string(
                            array_agg(
                                CONCAT(split_part(r.texto_libre,'||',1) , ' - ',
                                    (
                                        select split_part(r2.texto_libre,'||',1)
                                        from cpat.respuestas r2
                                        where r2.id_pregunta = 17 and r2.id_procedimiento = r.id_procedimiento and r.indice = r2.indice limit 1
                                    )
                                )
                            )
                        , '   |   ') as tipo_moneda_monto
                        from cpat.respuestas r where r.id_pregunta in (16) and r.id_procedimiento = _respuestas.id_procedimiento
                        into _tipo_moneda_monto;

                        varReturn.tipo_moneda_monto := _tipo_moneda_monto.tipo_moneda_monto;

                    END IF;
                END IF;

                varReturn.fecha_creacion := _procedimiento.fecha_creacion;
                varReturn.fecha_actualizacion := _procedimiento.fecha_actualizacion;
                varReturn.fecha_eliminacion := _procedimiento.fecha_eliminacion;

            fetch cursor2 into _respuestas;
            end loop;
            close cursor2;

            return next varReturn;
        fetch cursor1 into _procedimiento;
        end loop;
        close cursor1;
exception
    when others then
        _inssql = 'Error grave f_nomina_pa: ' || SQLERRM || ';';
        raise notice '%', _inssql::text;

        return next varReturn;
end;
$function$;
"""
    )


def downgrade():
    # restaura la definición original (CREATE OR REPLACE también elimina los SET de la nueva)
    op.execute(
        """
CREATE OR REPLACE FUNCTION cpat.f_nomina_pa(text[])
 RETURNS SETOF cpat.t_nomina_pa
 LANGUAGE plpgsql
AS $function$
declare
    varReturn cpat.t_nomina_pa;
    _procedimiento RECORD;
    _respuestas RECORD;
    _periodo_actual RECORD;
    _periodo_anterior RECORD;
    _estado_actual RECORD;
    _estado_anterior RECORD;
    _tipo_moneda_monto RECORD;
    _datos alias for $1;
    _inssql varchar := '';
    _ressql varchar := '';
    _perisql varchar := '';
    cursor1 refcursor;
    cursor2 refcursor;
    state text;
    _validado_ctd boolean;
    _validado_autoridad boolean;
    _estado_interop int4;
    _estado_notificacion int4;
    _trx_notificacion int4;
	_ministerio RECORD;

    -- Parametros
    --   1 = Nivel central/Municipios (0/1)
    --   2 = id_institucion
    --   3 = id_procedimiento
    /* Ejemplo de como invocar la función */
    /* ejecucion general */
    -- select * from cpat.f_nomina_pa(array['','','']);
    /* ejecucion nivel central */
    -- select * from cpat.f_nomina_pa(array['0','','']);
    /* ejecucion municipal */
    -- select * from cpat.f_nomina_pa(array['1','','']);
    /* ejecucion por institucion */
    -- select * from cpat.f_nomina_pa(array['','39','']);
    /* ejecucion por procedimiento */
    -- select * from cpat.f_nomina_pa(array['','','3033']);
    /*
	CREATE TYPE cpat.t_nomina_pa AS (
		codigo_ministerio varchar(50),
		ministerio text,
		codigo_institucion varchar(50),
		nombre_institucion text,
		indicador_transformacion_digital varchar(50),
		tipo_institucion varchar(50),
		detalle_tipo_institucion varchar(50),
		grupo_ltd varchar(50),
		sigla varchar(20),
		region varchar(200),
		tipologia_subdere varchar(50),
		validado_autoridad varchar(10),
		validado_ctd varchar(10),
		clasificacion_bid varchar(10),
		afecta_ltd varchar(10),
		seguimiento_ltd text,
		id_registro int4,
		codigo_registro varchar(50),
		nombre_registro text,
		tipo_registro text,
		soporte_electronico varchar(10),
		id_institucion int4,
		activo bool,
		estado_registro text,
		descripcion_registro text,
		codigo_rnt varchar(50),
		area_responsable text,
		cargo_responsable text,
		tipo_inicio text,
		acto_inicio text,
		acto_termino text,
		producto text,
		numero_ley text,
		url_ley text,
		otras_fuentes varchar(50),
		tipo_fuentenormativa text,
		pago_asociado varchar(50),
		tipo_moneda_monto text,
		tipo_usuario text,
		segmento_usuarios text,
		disponibilidad text,
		nivel_digitalizacion varchar(50),
		fecha_digitalizacion text,
		canal_digital varchar(10),
		canal_presencial varchar(10),
		canal_telefonico varchar(10),
		canal_autoatencion varchar(10),
		canal_transaccional_digital varchar(10),
		canal_transaccional_presencial varchar(10),
		canal_transaccional_telefonico varchar(10),
		canal_transaccional_autoatencion varchar(10),
		tipo_expediente varchar(80),
		acceso_expediente text,
		url_inicio text,
		ficha_chileatiende varchar(10),
		url_ficha_chileatiende text,
		numero_plataformas_electronicas varchar(10),
		alcance_plataformas_electronicas text,
		plataforma_simple_saas varchar(10),
		plataforma_simple_onpremise varchar(10),
		plataforma_oae_interno varchar(10),
		plataforma_oae_externo varchar(10),
		plataforma_transversales varchar(10),
		autenticacion_no_utiliza varchar(10),
		autenticacion_claveunica varchar(10),
		autenticacion_clave_tributaria varchar(10),
		autenticacion_mecanismo_propio varchar(10),
		autenticacion_mecanismo_propio_aprobado varchar(10),
		autenticacion_no_requiere varchar(10),
		autenticacion_funcionarios text,
		firma_electronica text,
		notificaciones varchar(10),
		etapa_inicio varchar(10),
		etapa_instruccion varchar(10),
		etapa_finalizacion varchar(10),
		medio_iniciacion text,
		medio_instruccion text,
		medio_finalizacion text,
		medio_comunicaciones text,
		medio_comunicaciones_personales text,
		datos_documentos_en_oae varchar(10),
		datos_documentos_en_oae_medio text,
		documento_notarial varchar(10),
		documento_notarial_nombre text,
		medio_comunicaciones_oficiales_oae text,
		observaciones text,
		programa_social_relacionado text,
		inicio_solicitud text,
		fecha_creacion text,
		fecha_actualizacion text,
		fecha_eliminacion text,
		estado_interop_id int4,
		estado_interop text,
		estado_notificacion_id int4,
		estado_notificacion text,
		utiliza_notificador varchar(10),
		trx_notificacion int4,
		exp_elect_digi_doc varchar(10),
		exp_elect_repo_doc varchar(10),
		exp_elect_meta_doc varchar(10),
		exp_elect_meta_exp varchar(10),
		exp_elect_gestor_exp varchar(10),
		exp_elect_traza_exp varchar(10),
		exp_elect_no_estd varchar(10),
		exp_elect_no_info varchar(10)
	);
    */
    begin
        SET datestyle='ISO, DMY';

        --raise notice 'datos %',_datos[1];
        --raise notice 'datos %',_datos[2];

        _inssql = 'select
                ic.codigo,
                ic.descripcion as nombre_institucion,
                ic.tipo,
                ic.sigla,
                ic.grupo_ltd,
                ic.region,
                ic.tipologia_subdere,
                ic.indicador_transformacion_digital,
				ic.afecta_ley_21180,
				ic.seguimiento_ltd,
				ic.clasificacion_bid,
                pa.id,
                pa.codigo_procedimiento,
                pa.nombre_proceso_administrativo,
                pa.tipo_procedimiento,
                pa.id_institucion,
                pa.activo,
                pa.estado,
                pa.descripcion,
                pa.codigo_rnt,
                pa.digital,
                pa.fecha_creacion,
                pa.fecha_actualizacion,
                pa.fecha_eliminacion,
				ic.ministerio_seguimiento
            from cpat.procedimiento_administrativo pa
            left join cpat.instituciones ic on pa.id_institucion = ic.id
            where pa.activo = true';

        if((length(_datos[3])) > 0 and (_datos[3]::integer > 0)) then
            _inssql = _inssql || ' and pa.id = ' || _datos[3]::integer;
        elsif(length(_datos[2]) > 0) then
            --raise notice 'Reporte de institucion';
            _inssql = _inssql || ' and ic.id = ' || _datos[2]::integer;
        elsif(length(_datos[1]) > 0) then
            --raise notice 'Reporte de admin';
            if(_datos[1]::integer = 0) then
                --raise notice 'Reporte de Nivel Central';
                _inssql = _inssql || ' and LOWER(ic.tipo) not in (''mun'',''municipalidad'')';
            else
                --raise notice 'Reporte de Municipios';
                _inssql = _inssql || ' and LOWER(ic.tipo) in (''mun'',''municipalidad'')';
            end if;
        end if;

        _inssql = _inssql || ' order by pa.id asc';

        --raise notice '_inssql %', _inssql;

        -- Se busca periodo activo o ultimo periodo de actualización cerrado
        if((select count(1) from cpat.periodos p where p.fecha_inicio < now() and p.fecha_fin > now()) = 0) then
            select * from cpat.periodos p where p.fecha_fin < now() order by p.id desc limit 1 into _periodo_actual;
        else
            select * from cpat.periodos p where p.fecha_inicio < now() and p.fecha_fin > now() into _periodo_actual;
        end if;

        select * from cpat.periodos p where p.id < _periodo_actual.id order by id desc limit 1 into _periodo_anterior;

        open cursor1 for execute _inssql;
        fetch cursor1 into _procedimiento;
        while found loop

            varReturn := null;

			IF _procedimiento.ministerio_seguimiento ~ '^[0-9]+$' THEN
				select m.codigo, m.descripcion from cpat.instituciones m where m.id = _procedimiento.ministerio_seguimiento::int into _ministerio;

	        	varReturn.codigo_ministerio := _ministerio.codigo;
	        	varReturn.ministerio := _ministerio.descripcion;
			END IF;

            case
                    -- Tipo de procedimiento
                WHEN _procedimiento.tipo_procedimiento = 'PA' THEN varReturn.tipo_registro := 'Procedimiento administrativo de función común';
                WHEN _procedimiento.tipo_procedimiento = 'PT' THEN varReturn.tipo_registro := 'Procedimiento administrativo de función específica';
                WHEN _procedimiento.tipo_procedimiento = 'TR' THEN varReturn.tipo_registro := 'Otra Tramitación';
                else null;
            end case;

            case
                    -- Soporte electronico
                WHEN _procedimiento.digital is true THEN varReturn.soporte_electronico := 'sí';
                else null;
            end case;

            case
                when _procedimiento.indicador_transformacion_digital is true then varReturn.indicador_transformacion_digital := 'Sí';
                else varReturn.indicador_transformacion_digital := null;
            end case;

            case
                when LOWER(_procedimiento.tipo) in ('mun','municipalidad') then varReturn.tipo_institucion := 'Municipalidad';
                else varReturn.tipo_institucion := 'Nivel central';
            end case;

            select * from cpat.f_detecta_cierre(_procedimiento.id_institucion,2) into _validado_ctd;
            case
                when _validado_ctd is true then varReturn.validado_ctd := 'Sí';
                else varReturn.validado_ctd := null;
            end case;

            select * from cpat.f_detecta_cierre(_procedimiento.id_institucion,3) into _validado_autoridad;
            case
                when _validado_autoridad is true then varReturn.validado_autoridad := 'Sí';
                else varReturn.validado_autoridad := null;
            end case;

            varReturn.codigo_institucion := _procedimiento.codigo;
            varReturn.nombre_institucion := _procedimiento.nombre_institucion;
            varReturn.detalle_tipo_institucion := _procedimiento.tipo;
            varReturn.grupo_ltd := _procedimiento.grupo_ltd;
            varReturn.region := _procedimiento.region;
            varReturn.sigla := _procedimiento.sigla;
            varReturn.tipologia_subdere := _procedimiento.tipologia_subdere;
            varReturn.id_registro := _procedimiento.id;
            varReturn.codigo_registro := _procedimiento.codigo_procedimiento;
            varReturn.nombre_registro := _procedimiento.nombre_proceso_administrativo;
            varReturn.id_institucion := _procedimiento.id_institucion;
            varReturn.activo := _procedimiento.activo;
            varReturn.estado_registro := _procedimiento.estado;
            varReturn.descripcion_registro := _procedimiento.descripcion;
            varReturn.codigo_rnt := _procedimiento.codigo_rnt;

            case
                when _procedimiento.clasificacion_bid is true then varReturn.clasificacion_bid := 'Sí';
                else varReturn.clasificacion_bid := null;
            end case;

            case
                when _procedimiento.afecta_ley_21180 = '0' then varReturn.afecta_ltd := 'No';
                when _procedimiento.afecta_ley_21180 = '1' then varReturn.afecta_ltd := 'Sí';
                else varReturn.afecta_ltd := null;
            end case;

            case
                when _procedimiento.seguimiento_ltd = '0' then varReturn.seguimiento_ltd := 'No';
                when _procedimiento.seguimiento_ltd = '1' then varReturn.seguimiento_ltd := 'Sí';
                when _procedimiento.seguimiento_ltd = '2' then varReturn.seguimiento_ltd := 'Sí, Seguimiento Corfo';
                when _procedimiento.seguimiento_ltd = '3' then varReturn.seguimiento_ltd := 'Sí, Seguimiento Hospitales';
				when _procedimiento.seguimiento_ltd = '4' then varReturn.seguimiento_ltd := 'Sí, Voluntario';
                else varReturn.seguimiento_ltd := null;
            end case;

            select * from cpat.f_estado_interop(_procedimiento.id) into _estado_interop;

            varReturn.estado_interop_id := _estado_interop;
            case
                -- Estado interop
                WHEN _estado_interop = 4 THEN varReturn.estado_interop := 'Interopera electrónicamente a través de la RIE';
                WHEN _estado_interop = 3 THEN varReturn.estado_interop := 'Interopera electrónicamente';
                WHEN _estado_interop = 2 THEN varReturn.estado_interop := 'Interoperabilidad electrónica parcial';
                WHEN _estado_interop = 1 THEN varReturn.estado_interop := 'No interopera electrónicamente';
                else varReturn.estado_interop := null;
            end case;

            select * from cpat.f_estado_notificaciones(_procedimiento.id) into _estado_notificacion;

            varReturn.estado_notificacion_id := _estado_notificacion;
            case
                -- Estado notificación
                WHEN _estado_notificacion = 2 THEN varReturn.estado_notificacion := 'Medios electrónicos';
                WHEN _estado_notificacion = 1 THEN varReturn.estado_notificacion := 'Medios físicos';
                else varReturn.estado_notificacion := null;
            end case;

            select sum(cantidad_trx) from cpat.procedimientos_integraciones where id_procedimiento = _procedimiento.id
            into _trx_notificacion;

            varReturn.trx_notificacion := _trx_notificacion;
            case
                -- Notifica mediante notificador
                WHEN _trx_notificacion > 0 THEN varReturn.utiliza_notificador := 'Sí';
                ELSE varReturn.utiliza_notificador := null;
            end case;

            _ressql = 'select
                r.id_pregunta,
                r.id_alternativa,
                r.id_procedimiento,
                r.texto_libre,
                a.labels
            FROM cpat.respuestas r
            join cpat.preguntas p on r.id_pregunta = p.id_pregunta
            join cpat.alternativas a on r.id_alternativa = a.id_alternativa
            where r.id_procedimiento = '|| _procedimiento.id ||
            ' order by p.secuencia asc';

            open cursor2 for execute _ressql;
            fetch cursor2 into _respuestas;
            while found loop

                -- raise notice 'respuestas: %',_respuestas;

                case
                    -- 4 Área responsable
                    WHEN _respuestas.id_pregunta = 4 THEN varReturn.area_responsable := _respuestas.labels;

                    -- 5 Cargo del o la responsable
                    WHEN _respuestas.id_pregunta = 5 THEN varReturn.cargo_responsable := _respuestas.texto_libre;

                    -- 6 Tipo de inicio
                    WHEN _respuestas.id_pregunta = 6 THEN varReturn.tipo_inicio := _respuestas.labels;

                    -- 68 Acto de inicio
                    WHEN _respuestas.id_pregunta = 68 THEN varReturn.acto_inicio := _respuestas.texto_libre;

                    -- 69 Acto de término
                    WHEN _respuestas.id_pregunta = 69 THEN varReturn.acto_termino := _respuestas.texto_libre;

                    -- 8 Producto institucional relacionado
                    WHEN _respuestas.id_pregunta = 8 THEN varReturn.producto := _respuestas.labels;

                    -- 9 Número Ley
                    WHEN _respuestas.id_pregunta = 9 THEN varReturn.numero_ley := _respuestas.texto_libre;

                    -- 10   URL de la Ley en LeyChile (Biblioteca del Congreso Nacional de Chile)
                    WHEN _respuestas.id_pregunta = 10 THEN varReturn.url_ley := _respuestas.texto_libre;

                    -- 11 Otras fuentes normativas
                    WHEN _respuestas.id_pregunta = 11 THEN varReturn.otras_fuentes := _respuestas.labels;

                    -- 12   Tipo de fuente(s) normativa(s)
                    WHEN _respuestas.id_pregunta = 12 THEN varReturn.tipo_fuentenormativa := split_part(_respuestas.texto_libre,'||',1);

                    -- 15   Pago asociado
                    WHEN _respuestas.id_pregunta = 15 THEN varReturn.pago_asociado := _respuestas.labels;

                    /*
                    -- 16   Tipo de moneda para realizar pago
                    WHEN _respuestas.id_pregunta = 16 THEN varReturn.tipo_moneda := _respuestas.texto_libre;

                    -- 17   Monto a pagar
                    WHEN _respuestas.id_pregunta = 17 THEN varReturn.monto := split_part(_respuestas.texto_libre,'||',1);
                    */
                    -- 18   Tipo de usuario(a)
                    WHEN _respuestas.id_pregunta = 18 THEN varReturn.tipo_usuario := _respuestas.labels;

                    -- 19   Segmento de usuarios(as)
                    WHEN _respuestas.id_pregunta = 19 THEN varReturn.segmento_usuarios := _respuestas.labels;
                    /*
                    -- 20   Relación con el Registro Social de Hogares (RSH) y/o con el Registro de Información Social (RIS) para la selección de sus usuarios
                    WHEN _respuestas.id_pregunta = 20 THEN varReturn.relacion_rsh := _respuestas.texto_libre;
                    */
                    -- 105  Disponibilidad para su realización
                    WHEN _respuestas.id_pregunta = 105 THEN varReturn.disponibilidad := _respuestas.labels;

                    -- 23   Nivel de digitalización
                    WHEN _respuestas.id_pregunta = 23 THEN varReturn.nivel_digitalizacion := _respuestas.labels;
                    -- 24   Fecha de digitalización
                    WHEN _respuestas.id_pregunta = 24 THEN varReturn.fecha_digitalizacion := _respuestas.texto_libre;

                    /*
                    -- 26   Canal(es) disponible(s) de atención
                    WHEN _respuestas.id_pregunta = 26 then
                        case
                            -- 94   Canal digital
                            WHEN _respuestas.id_alternativa = 94 THEN varReturn.canal_digital := 'Sí';
                            -- 95   Canal presencial
                            WHEN _respuestas.id_alternativa = 95 THEN varReturn.canal_presencial := 'Sí';
                            -- 96   Canal telefónico
                            WHEN _respuestas.id_alternativa = 96 THEN varReturn.canal_telefonico := 'Sí';
                            -- 97   Módulos de autoatención
                            WHEN _respuestas.id_alternativa = 97 THEN varReturn.canal_autoatencion := 'Sí';
                            else null;
                        end case;
                    */
                    -- 27   Canal(es) transaccional(es)
                    WHEN _respuestas.id_pregunta = 27 then
                        case
                            -- 98   Canal digital
                            WHEN _respuestas.id_alternativa = 98 THEN varReturn.canal_transaccional_digital := 'Sí';
                            -- 99   Canal presencial
                            WHEN _respuestas.id_alternativa = 99 THEN varReturn.canal_transaccional_presencial := 'Sí';
                            -- 100  Canal telefónico
                            WHEN _respuestas.id_alternativa = 100 THEN varReturn.canal_transaccional_telefonico := 'Sí';
                            -- 101  Módulos de autoatención
                            WHEN _respuestas.id_alternativa = 101 THEN varReturn.canal_transaccional_autoatencion := 'Sí';
                            else null;
                        end case;

                    -- 28   Tipo de expediente
                    WHEN _respuestas.id_pregunta = 28 THEN varReturn.tipo_expediente := _respuestas.labels;

                    -- 29   Acceso al expediente electrónico por parte de los(as) interesados(as)
                    WHEN _respuestas.id_pregunta = 29 THEN varReturn.acceso_expediente := _respuestas.labels;

                    -- 62   URL del inicio
                    WHEN _respuestas.id_pregunta = 62 THEN varReturn.url_inicio := _respuestas.texto_libre;

                    -- 63   Ficha ChileAtiende relacionada
                    WHEN _respuestas.id_pregunta = 63 THEN varReturn.ficha_chileAtiende := _respuestas.labels;

                    -- 72   URL de ficha ChileAtiende
                    WHEN _respuestas.id_pregunta = 72 THEN varReturn.url_ficha_chileAtiende := _respuestas.texto_libre;

                    -- 30   Número de plataformas electrónicas que intervienen en el soporte electrónico
                    WHEN _respuestas.id_pregunta = 30 THEN varReturn.numero_plataformas_electronicas := _respuestas.texto_libre;

                    -- 32   Alcance de las plataformas electrónicas que soportan el registro
                    WHEN _respuestas.id_pregunta = 32 THEN varReturn.alcance_plataformas_electronicas := _respuestas.labels;

                    -- 100  Plataforma o sistema utilizado para la digitalización
                    WHEN _respuestas.id_pregunta = 100 THEN
                        case
                            -- 241  SIMPLE con modalidad Saas (como servicio dispuesto por DGD)
                            WHEN _respuestas.id_alternativa = 241 THEN varReturn.plataforma_simple_saas := 'Sí';
                            -- 242  SIMPLE con modalidad On premise (instalación local o servidores propios)
                            WHEN _respuestas.id_alternativa = 242 THEN varReturn.plataforma_simple_onpremise := 'Sí';
                            -- 243  Plataformas desarrolladas por la misma institución (equipo propio de la institución)
                            WHEN _respuestas.id_alternativa = 243 THEN varReturn.plataforma_oae_interno := 'Sí';
                            -- 244  Plataformas desarrolladas por la misma institución (provisto externamente)
                            WHEN _respuestas.id_alternativa = 244 THEN varReturn.plataforma_oae_externo := 'Sí';
                            -- 245  Plataformas transversales provistas por el Estado
                            WHEN _respuestas.id_alternativa = 245 THEN varReturn.plataforma_transversales := 'Sí';
                            else null;
                        end case;

                    -- 33   Mecanismo de autenticación digital
                    WHEN _respuestas.id_pregunta = 33 then
                        case
                            -- 117  No utiliza mecanismo de autenticación
                            WHEN _respuestas.id_alternativa = 117 THEN varReturn.autenticacion_no_utiliza := 'Sí';
                            -- 118  Utiliza ClaveÚnica
                            WHEN _respuestas.id_alternativa = 118 THEN varReturn.autenticacion_claveunica := 'Sí';
                            -- 119  Utiliza Clave Tributaria
                            WHEN _respuestas.id_alternativa = 119 THEN varReturn.autenticacion_clave_tributaria := 'Sí';
                            -- 120  Utiliza un mecanismo de autenticación propio
                            WHEN _respuestas.id_alternativa = 120 THEN varReturn.autenticacion_mecanismo_propio := 'Sí';
                            -- 769	Utiliza un mecanismo de autenticación propio aprobado por SGD
                            WHEN _respuestas.id_alternativa = 769 THEN
                                varReturn.autenticacion_mecanismo_propio_aprobado := 'Sí';
                            -- 770	No se requiere autenticar digitalmente al usuario (este caso sólo aplica cuando se puede realizar digitalmente la transacción, pero no es obligatorio que un usuario se autentique, como en el caso de algunas denuncias anónimas)
                            WHEN _respuestas.id_alternativa = 770 THEN
                                varReturn.autenticacion_no_requiere := 'Sí';
                                else null;
                            end case;

                    -- 106 Mecanismo de autenticación digital para funcionarios
                    WHEN _respuestas.id_pregunta = 106 THEN varReturn.autenticacion_funcionarios := _respuestas.labels;

                    -- 34 Firma electrónica Avanzada
                    WHEN _respuestas.id_pregunta = 34 THEN varReturn.firma_electronica := _respuestas.labels;

                    -- 35 Notificación(es) practicada(s)
                    WHEN _respuestas.id_pregunta = 35 THEN varReturn.notificaciones := _respuestas.labels;

                    -- 36   Etapa en la que se practica(n) la(s) notificación(es)
                    WHEN _respuestas.id_pregunta = 36 then
                        case
                            -- 128  Etapa de inicio
                            WHEN _respuestas.id_alternativa = 128 THEN varReturn.etapa_inicio := 'Sí';
                            -- 129  Etapa de instrucción
                            WHEN _respuestas.id_alternativa = 129 THEN varReturn.etapa_instruccion := 'Sí';
                            -- 130  Etapa de finalización
                            WHEN _respuestas.id_alternativa = 130 THEN varReturn.etapa_finalizacion := 'Sí';
                            else varReturn.etapa_finalizacion := '';
                        end case;

                    -- 37   Medio utilizado para notificar en la etapa de iniciación
                    WHEN _respuestas.id_pregunta = 37 THEN varReturn.medio_iniciacion := _respuestas.labels;

                    -- 73   Medio utilizado para notificar en la etapa de instrucción
                    WHEN _respuestas.id_pregunta = 73 THEN varReturn.medio_instruccion := _respuestas.labels;

                    -- 74   Medio utilizado para notificar en la etapa de finalización
                    WHEN _respuestas.id_pregunta = 74 THEN varReturn.medio_finalizacion := _respuestas.labels;

                    -- 66   Medio utilizado para enviar comunicaciones
                    WHEN _respuestas.id_pregunta = 66 THEN varReturn.medio_comunicaciones := _respuestas.labels;

                    -- 67   Medio utilizado para enviar comunicaciones personales o de seguimiento
                    WHEN _respuestas.id_pregunta = 67 THEN varReturn.medio_comunicaciones_personales := _respuestas.labels;

                    -- 42   Dato, documentos(certificados) y/o expedientes en poder de otros órganos de la Administración del Estado
                    WHEN _respuestas.id_pregunta = 42 THEN varReturn.datos_documentos_en_oae := _respuestas.labels;

                    -- 43   Medio utilizado para obtener el dato, documento (certificado) y/o expediente
                    WHEN _respuestas.id_pregunta = 43 THEN varReturn.datos_documentos_en_oae_medio := _respuestas.labels;

                    -- 59   Documento(s) notarial(es)
                    WHEN _respuestas.id_pregunta = 59 THEN varReturn.documento_notarial := _respuestas.texto_libre;

                    -- 60   Nombre del documento notarial relacionado
                    WHEN _respuestas.id_pregunta = 60 THEN varReturn.documento_notarial_nombre := _respuestas.texto_libre;

                    -- 101  Medio utilizado para enviar comunicaciones oficiales entre órganos de la Administración del Estado
                    WHEN _respuestas.id_pregunta = 101 THEN varReturn.medio_comunicaciones_oficiales_oae := _respuestas.labels;

                    -- 61   Opcionalmente se puede dejar cualquier información considerada relevante sobre este registro
                    WHEN _respuestas.id_pregunta = 61 THEN varReturn.observaciones := _respuestas.texto_libre;

                    -- 109  Programa social relacionado
                    WHEN _respuestas.id_pregunta = 109 THEN varReturn.programa_social_relacionado := _respuestas.labels;

                    -- 107  Inicio de solicitud
                    WHEN _respuestas.id_pregunta = 107 THEN varReturn.inicio_solicitud := _respuestas.labels;

                    -- 110 Área responsable
                    WHEN _respuestas.id_pregunta = 110 then
                        case
                            -- 763	Cuenta con el protocolo de digitalización de documentos físicos
                            WHEN _respuestas.id_alternativa = 763 THEN
                                varReturn.exp_elect_digi_doc := 'Sí';
                            -- 764	Cuenta con un repositorio documental estandarizado
                            WHEN _respuestas.id_alternativa = 764 THEN
                                varReturn.exp_elect_repo_doc := 'Sí';
                            -- 765	Cuenta con metadatos para los documentos electrónicos
                            WHEN _respuestas.id_alternativa = 765 THEN
                                varReturn.exp_elect_meta_doc := 'Sí';
                            -- 766	Cuenta con metadatos para los expedientes electrónicos
                            WHEN _respuestas.id_alternativa = 766 THEN
                                varReturn.exp_elect_meta_exp := 'Sí';
                            -- 767	Cuenta con un gestor de expedientes habilitado
                            WHEN _respuestas.id_alternativa = 767 THEN
                                varReturn.exp_elect_gestor_exp := 'Sí';
                            -- 768	Cuenta con registro de trazabilidad del expediente electrónico
                            WHEN _respuestas.id_alternativa = 768 THEN
                                varReturn.exp_elect_traza_exp := 'Sí';
							-- 771	No cuento con estos estándares
							WHEN _respuestas.id_alternativa = 771 THEN
                                varReturn.exp_elect_no_estd := 'Sí';
							-- 772	No tengo información, el expediente electrónico es dispuesto por una plataforma transversal del Estado
							WHEN _respuestas.id_alternativa = 772 THEN
                                varReturn.exp_elect_no_info := 'Sí';
                            else null;
                        end case;

                    ELSE null;
                end case;


                -- 15   Pago asociado
                IF _respuestas.id_pregunta = 15 THEN
                    --166   En algunos casos
                    --62    No
                    --61    Sí
                    --_tipo_moneda_monto := null;
                    IF _respuestas.id_alternativa in (61,166) THEN

                        select array_to_string(
                            array_agg(
                                CONCAT(split_part(r.texto_libre,'||',1) , ' - ',
                                    (
                                        select split_part(r2.texto_libre,'||',1)
                                        from cpat.respuestas r2
                                        where r2.id_pregunta = 17 and r2.id_procedimiento = r.id_procedimiento and r.indice = r2.indice limit 1
                                    )
                                )
                            )
                        , '   |   ') as tipo_moneda_monto
                        from cpat.respuestas r where r.id_pregunta in (16) and r.id_procedimiento = _respuestas.id_procedimiento
                        into _tipo_moneda_monto;

                        varReturn.tipo_moneda_monto := _tipo_moneda_monto.tipo_moneda_monto;

                    END IF;
                END IF;

                varReturn.fecha_creacion := _procedimiento.fecha_creacion;
                varReturn.fecha_actualizacion := _procedimiento.fecha_actualizacion;
                varReturn.fecha_eliminacion := _procedimiento.fecha_eliminacion;

            fetch cursor2 into _respuestas;
            end loop;
            close cursor2;

            return next varReturn;
        fetch cursor1 into _procedimiento;
        end loop;
        close cursor1;
exception
    when others then
        _inssql = 'Error grave f_nomina_pa: ' || SQLERRM || ';';
        raise notice '%', _inssql::text;

        return next varReturn;
end;
$function$;
"""
    )
    op.execute("""DROP FUNCTION public.f_nomina_pa_res(_text);""")
