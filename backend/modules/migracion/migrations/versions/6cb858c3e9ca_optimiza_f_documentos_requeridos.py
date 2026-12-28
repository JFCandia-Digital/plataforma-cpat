"""optimiza f_documentos_requeridos

Reemplaza cpat.f_documentos_requeridos por una versión basada en conjuntos: sin cursor, sin SQL
armado por concatenación, sin las 17 subconsultas correlacionadas por respuesta ni llamadas por fila
a f_estado_interop y f_detecta_cierre. Misma firma, mismas filas y mismo orden.

Revision ID: 6cb858c3e9ca
Revises: 2598237f87bc
Create Date: 2026-11-05 17:32:03.729055

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "6cb858c3e9ca"
down_revision = "2598237f87bc"
branch_labels = None
depends_on = None


def _asegurar_tipo() -> None:
    # El tipo venía del volcado. Alembic no lo creaba: una base vacía lo necesita
    # antes de CREATE FUNCTION ... RETURNS SETOF cpat.t_documentos_requeridos.
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1
                FROM pg_type t
                JOIN pg_namespace n ON n.oid = t.typnamespace
                WHERE n.nspname = 'cpat' AND t.typname = 't_documentos_requeridos'
            ) THEN
                CREATE TYPE cpat.t_documentos_requeridos AS (
                    codigo_procedimiento varchar(30),
                    nombre_proceso_administrativo text,
                    datos varchar(30),
                    medios text,
                    institucion_usuarios text,
                    institucion_manual text,
                    documento_usuarios text,
                    nombre_usuarios text,
                    tipo_manual text,
                    documento_manual text,
                    nombre_manual text,
                    medio_interop text,
                    dato_manual text,
                    institucion_proveedora text,
                    institucion_interopera text,
                    servicio_web text,
                    nombre_servicio_web text,
                    nombre_set_de_datos text,
                    estado_procedimiento text,
                    id_procedimiento int4,
                    codigo_rnt varchar(30),
                    codigo_institucion varchar(30),
                    nombre_institucion text,
                    indice int4,
                    region varchar(100),
                    validado_autoridad varchar(10),
                    tipo_registro text,
                    grupo_ltd varchar(50),
                    tipo_institucion varchar(50),
                    estado_interop_id int4,
                    estado_interop text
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
CREATE OR REPLACE FUNCTION cpat.f_documentos_requeridos(text[])
 RETURNS SETOF cpat.t_documentos_requeridos
 LANGUAGE plpgsql
 STABLE
 SET plan_cache_mode = force_custom_plan   -- plan por llamada: los filtros cambian mucho el volumen
AS $function$
/*
    Datos y documentos en poder de otros órganos del Estado: una fila por cada documento (índice)
    declarado. Solo procedimientos activos cuya última respuesta a la pregunta 42 es 140 (Sí).

    Parámetros (text[]), con precedencia 3 > 2 > 1:
      [1] Nivel: '0' = nivel central, '1' = municipios
      [2] id_institucion
      [3] id_procedimiento

    Ejemplos:
      select * from cpat.f_documentos_requeridos(array['','','']);      -- general
      select * from cpat.f_documentos_requeridos(array['0','','']);     -- nivel central
      select * from cpat.f_documentos_requeridos(array['1','','']);     -- municipal
      select * from cpat.f_documentos_requeridos(array['','129','']);   -- por institución
      select * from cpat.f_documentos_requeridos(array['','','600']);   -- por procedimiento
*/
DECLARE
    _datos   ALIAS FOR $1;
    _id_proc int;
    _id_inst int;
    _insts   int[];   -- instituciones del nivel pedido (central o municipal)
BEGIN
    IF length(_datos[3]) > 0 AND _datos[3]::int > 0 THEN
        _id_proc := _datos[3]::int;
    ELSIF length(_datos[2]) > 0 THEN
        _id_inst := _datos[2]::int;
    ELSIF length(_datos[1]) > 0 THEN
        -- se resuelve antes como lista de ids: el planificador estima muy mal lower(tipo) IN (...)
        -- dentro de la consulta y elige planes muy lentos en el modo municipal
        _insts := ARRAY(SELECT ii.id
                          FROM cpat.instituciones ii
                         WHERE CASE WHEN _datos[1]::int = 0 THEN lower(ii.tipo) NOT IN ('mun','municipalidad')
                                    ELSE lower(ii.tipo) IN ('mun','municipalidad') END);
    END IF;

    RETURN QUERY
    WITH base AS (
        SELECT pa.id, pa.codigo_procedimiento, pa.tipo_procedimiento, pa.nombre_proceso_administrativo,
               pa.estado, pa.codigo_rnt,
               ic.id AS institucion_id, ic.codigo, ic.descripcion AS institucion, ic.grupo_ltd, ic.tipo,
               ic.region, ic.afecta_ley_21180, ic.seguimiento_ltd, ic.clasificacion_bid
          FROM cpat.procedimiento_administrativo pa
          LEFT JOIN cpat.instituciones ic ON ic.id = pa.id_institucion
         WHERE pa.activo = true
           AND (_id_proc IS NULL OR pa.id = _id_proc)
           AND (_id_inst IS NULL OR ic.id = _id_inst)
           AND (_insts IS NULL OR pa.id_institucion = ANY (_insts))
    ),
    -- última respuesta a la pregunta 42 (usa datos/documentos de otros órganos del Estado)
    p42 AS (
        SELECT DISTINCT ON (r.id_procedimiento)
               r.id_procedimiento, r.id_alternativa, split_part(r.texto_libre, '||', 1) AS texto
          FROM cpat.respuestas r
         WHERE r.id_pregunta = 42 AND r.id_procedimiento IN (SELECT id FROM base)
         ORDER BY r.id_procedimiento, r.fecha_creacion DESC, r.id DESC
    ),
    con_datos AS (
        SELECT * FROM p42 WHERE id_alternativa = 140
    ),
    -- una fila por cada índice presente en las preguntas del bloque, con la última respuesta
    -- de ese índice para cada pregunta
    docs AS (
        SELECT r.id_procedimiento, r.indice,
               (array_agg(split_part(r.texto_libre, '||', 1) ORDER BY r.fecha_creacion DESC, r.id DESC)
                    FILTER (WHERE r.id_pregunta = 43))[1] AS medios,
               (array_agg(split_part(r.texto_libre, '||', 1) ORDER BY r.fecha_creacion DESC, r.id DESC)
                    FILTER (WHERE r.id_pregunta = 84))[1] AS institucion_usuarios,
               (array_agg(split_part(r.texto_libre, '||', 1) ORDER BY r.fecha_creacion DESC, r.id DESC)
                    FILTER (WHERE r.id_pregunta = 87))[1] AS institucion_manual,
               (array_agg(split_part(r.texto_libre, '||', 1) ORDER BY r.fecha_creacion DESC, r.id DESC)
                    FILTER (WHERE r.id_pregunta = 85))[1] AS documento_usuarios,
               (array_agg(split_part(r.texto_libre, '||', 1) ORDER BY r.fecha_creacion DESC, r.id DESC)
                    FILTER (WHERE r.id_pregunta = 86))[1] AS nombre_usuarios,
               (array_agg(split_part(r.texto_libre, '||', 1) ORDER BY r.fecha_creacion DESC, r.id DESC)
                    FILTER (WHERE r.id_pregunta = 88))[1] AS tipo_manual,
               (array_agg(split_part(r.texto_libre, '||', 1) ORDER BY r.fecha_creacion DESC, r.id DESC)
                    FILTER (WHERE r.id_pregunta = 89))[1] AS documento_manual,
               (array_agg(split_part(r.texto_libre, '||', 1) ORDER BY r.fecha_creacion DESC, r.id DESC)
                    FILTER (WHERE r.id_pregunta = 90))[1] AS nombre_manual,
               (array_agg(split_part(r.texto_libre, '||', 1) ORDER BY r.fecha_creacion DESC, r.id DESC)
                    FILTER (WHERE r.id_pregunta = 91))[1] AS medio_interop,
               (array_agg(split_part(r.texto_libre, '||', 1) ORDER BY r.fecha_creacion DESC, r.id DESC)
                    FILTER (WHERE r.id_pregunta = 92))[1] AS dato_manual,
               (array_agg(split_part(r.texto_libre, '||', 1) ORDER BY r.fecha_creacion DESC, r.id DESC)
                    FILTER (WHERE r.id_pregunta = 93))[1] AS institucion_proveedora,
               (array_agg(split_part(r.texto_libre, '||', 1) ORDER BY r.fecha_creacion DESC, r.id DESC)
                    FILTER (WHERE r.id_pregunta = 94))[1] AS institucion_interopera,
               (array_agg(split_part(r.texto_libre, '||', 1) ORDER BY r.fecha_creacion DESC, r.id DESC)
                    FILTER (WHERE r.id_pregunta = 95))[1] AS servicio_web,
               (array_agg(split_part(r.texto_libre, '||', 1) ORDER BY r.fecha_creacion DESC, r.id DESC)
                    FILTER (WHERE r.id_pregunta = 97))[1] AS nombre_servicio_web,
               (array_agg(split_part(r.texto_libre, '||', 1) ORDER BY r.fecha_creacion DESC, r.id DESC)
                    FILTER (WHERE r.id_pregunta = 99))[1] AS nombre_set_de_datos
          FROM cpat.respuestas r
         WHERE r.id_pregunta IN (42,43,84,87,85,86,88,89,90,91,92,93,94,95,97,99)
           AND r.id_procedimiento IN (SELECT id_procedimiento FROM con_datos)
         GROUP BY r.id_procedimiento, r.indice
    ),
    -- estado de interoperabilidad del procedimiento (antes f_estado_interop), sobre las
    -- respuestas más recientes de las preguntas 43 (medio) y 91 (medio de interoperabilidad)
    interop AS (
        SELECT d.id_procedimiento,
               CASE
                 WHEN count(*) =
                      count(*) FILTER (WHERE d.medio43 = 145 AND d.medio91 = 213)            THEN 4
                 WHEN count(*) FILTER (WHERE d.medio43 = 145 AND d.medio91 = 214) > 0
                  AND count(*) =
                      count(*) FILTER (WHERE d.medio43 = 145)                                THEN 3
                 WHEN count(*) FILTER (WHERE d.medio43 = 145) > 0
                  AND count(*) >
                      count(*) FILTER (WHERE d.medio43 = 145)                                THEN 2
                 ELSE 1
               END AS estado
          FROM (SELECT r.id_procedimiento, r.indice,
                       (array_agg(r.id_alternativa ORDER BY r.fecha_creacion DESC, r.id DESC)
                            FILTER (WHERE r.id_pregunta = 43))[1] AS medio43,
                       (array_agg(r.id_alternativa ORDER BY r.fecha_creacion DESC, r.id DESC)
                            FILTER (WHERE r.id_pregunta = 91))[1] AS medio91,
                       bool_or(r.id_pregunta = 43) AS tiene43
                  FROM cpat.respuestas r
                 WHERE r.id_pregunta IN (43, 91)
                   AND r.id_procedimiento IN (SELECT id_procedimiento FROM con_datos)
                 GROUP BY r.id_procedimiento, r.indice) d
         WHERE d.tiene43
         GROUP BY d.id_procedimiento
    ),
    -- validado_autoridad (antes f_detecta_cierre(..., 3)): aprobado por la autoridad en algún período
    autoridad AS (
        SELECT DISTINCT pi.oae_id
          FROM cpat.periodos_instituciones pi
         WHERE pi.estado = 4 AND pi.oae_id IN (SELECT institucion_id FROM base)
    )
    SELECT
        b.codigo_procedimiento::varchar(30)   AS codigo_procedimiento,
        b.nombre_proceso_administrativo::text AS nombre_proceso_administrativo,
        cd.texto::varchar(30)                 AS datos,
        d.medios::text                 AS medios,
        d.institucion_usuarios::text   AS institucion_usuarios,
        d.institucion_manual::text     AS institucion_manual,
        d.documento_usuarios::text     AS documento_usuarios,
        d.nombre_usuarios::text        AS nombre_usuarios,
        d.tipo_manual::text            AS tipo_manual,
        d.documento_manual::text       AS documento_manual,
        d.nombre_manual::text          AS nombre_manual,
        d.medio_interop::text          AS medio_interop,
        d.dato_manual::text            AS dato_manual,
        d.institucion_proveedora::text AS institucion_proveedora,
        d.institucion_interopera::text AS institucion_interopera,
        d.servicio_web::text           AS servicio_web,
        d.nombre_servicio_web::text    AS nombre_servicio_web,
        d.nombre_set_de_datos::text    AS nombre_set_de_datos,
        b.estado::text                        AS estado_procedimiento,
        b.id::int                             AS id_procedimiento,
        b.codigo_rnt::varchar(30)             AS codigo_rnt,
        b.codigo::varchar(30)                 AS codigo_institucion,
        b.institucion::text                   AS nombre_institucion,
        d.indice::int                         AS indice,
        b.region::varchar(100)                AS region,
        (CASE WHEN au.oae_id IS NOT NULL THEN 'Sí' END)::varchar(10) AS validado_autoridad,
        (CASE b.tipo_procedimiento
            WHEN 'PA' THEN 'Procedimiento administrativo de función común'
            WHEN 'PT' THEN 'Procedimiento administrativo de función específica'
            WHEN 'TR' THEN 'Otra Tramitación' END)::text AS tipo_registro,
        b.grupo_ltd::varchar(50)              AS grupo_ltd,
        (CASE WHEN lower(b.tipo) IN ('mun','municipalidad') THEN 'Municipalidad' ELSE 'Nivel central' END)::varchar(50) AS tipo_institucion,
        coalesce(io.estado, 1)::int           AS estado_interop_id,
        (CASE coalesce(io.estado, 1)
            WHEN 4 THEN 'Interopera electrónicamente a través de la RIE'
            WHEN 3 THEN 'Interopera electrónicamente'
            WHEN 2 THEN 'Interoperabilidad electrónica parcial'
            WHEN 1 THEN 'No interopera electrónicamente' END)::text AS estado_interop,
        (CASE WHEN b.clasificacion_bid IS TRUE THEN 'Sí' END)::varchar(10) AS clasificacion_bid,
        (CASE b.afecta_ley_21180 WHEN '0' THEN 'No' WHEN '1' THEN 'Sí' END)::varchar(10) AS afecta_ltd,
        (CASE b.seguimiento_ltd
            WHEN '0' THEN 'No'
            WHEN '1' THEN 'Sí'
            WHEN '2' THEN 'Sí, Seguimiento Corfo'
            WHEN '3' THEN 'Sí, Seguimiento Hospitales'
            WHEN '4' THEN 'Sí, Voluntario' END)::text AS seguimiento_ltd
      FROM docs d
      JOIN con_datos cd      ON cd.id_procedimiento = d.id_procedimiento
      JOIN base b            ON b.id = d.id_procedimiento
      LEFT JOIN interop io   ON io.id_procedimiento = d.id_procedimiento
      LEFT JOIN autoridad au ON au.oae_id = b.institucion_id
     ORDER BY b.id, d.indice;
END;
$function$;
"""
    )
    op.execute("""
CREATE OR REPLACE FUNCTION public.f_documentos_requeridos_res(text[])
 RETURNS SETOF cpat.t_documentos_requeridos
 LANGUAGE plpgsql
AS $function$
declare
    varReturn cpat.t_documentos_requeridos;
    _procedimiento RECORD;
    _validado_autoridad boolean;
    _datos alias for $1;
    _inssql varchar := '';
    cursor1 refcursor;
    _estado_interop int4;

    -- Parametros
    --   1 = Nivel central/Municipios (0/1)
    --   2 = id_institucion
    --   2 = id_procedimiento
    /* Ejemplo de como invocar la función */
	--ejecucion general
    -- select * from cpat.f_documentos_requeridos(array['','','']);
    --ejecucion nivel central
    -- select * from cpat.f_documentos_requeridos(array['0','','']);
    -- ejecucion municipal
    -- select * from cpat.f_documentos_requeridos(array['1','','']);
    -- ejecucion por institucion
    -- select * from cpat.f_documentos_requeridos(array['','129','']);
    -- ejecucion por procedimiento
    -- select * from cpat.f_documentos_requeridos(array['','','600']);
    
    
    --DROP TYPE cpat.t_documentos_requeridos;
    /* 
    CREATE TYPE cpat.t_documentos_requeridos AS (
        codigo_procedimiento varchar(30),
        nombre_proceso_administrativo text,
        datos varchar(30),
        medios text,
        institucion_usuarios text,
        institucion_manual text,
        documento_usuarios text,
        nombre_usuarios text,
        tipo_manual text,
        documento_manual text,
        nombre_manual text,
        medio_interop text,
        dato_manual text,
        institucion_proveedora text,
        institucion_interopera text,
        servicio_web text,
        nombre_servicio_web text,
        nombre_set_de_datos text,
        estado_procedimiento text,
        id_procedimiento int4,
        codigo_rnt varchar(30),
        codigo_institucion varchar(30),
        nombre_institucion text,
        indice int4,
        region varchar(100),
        validado_autoridad varchar(10),
        tipo_registro text,
        grupo_ltd varchar(50),
        tipo_institucion varchar(50),
        estado_interop_id int4,
        estado_interop text
    );
    */
    
begin
    SET datestyle='ISO, DMY';

    _inssql = 'select 
        ic.id as institucion_id, ic.codigo, ic.descripcion as institucion, ic.grupo_ltd, ic.tipo, pa.codigo_procedimiento, pa.tipo_procedimiento, 
		pa.nombre_proceso_administrativo, pa.estado, r.id_procedimiento, pa.codigo_rnt, r.indice, ic.region,
		ic.afecta_ley_21180, ic.seguimiento_ltd, ic.clasificacion_bid,
        (select r1.id_alternativa from cpat.respuestas r1  where r1.id_pregunta  = 42 and r.id_procedimiento = r1.id_procedimiento  order by fecha_creacion desc limit 1) as datos_id,
        (select split_part(r1.texto_libre,''||'',1) from cpat.respuestas r1  where r1.id_pregunta  = 42 and r.id_procedimiento = r1.id_procedimiento  order by fecha_creacion desc limit 1) as datos_text,
        (select split_part(r2.texto_libre,''||'',1) from cpat.respuestas r2  where r2.id_pregunta  = 43 and r.id_procedimiento = r2.id_procedimiento  and r.indice = r2.indice  order by fecha_creacion desc limit 1) as medios_text,
        (select split_part(r3.texto_libre,''||'',1) from cpat.respuestas r3  where r3.id_pregunta  = 84 and r.id_procedimiento = r3.id_procedimiento  and r.indice = r3.indice  order by fecha_creacion desc limit 1) as institucion_usuarios_text,
        (select split_part(r4.texto_libre,''||'',1) from cpat.respuestas r4  where r4.id_pregunta  = 87 and r.id_procedimiento = r4.id_procedimiento  and r.indice = r4.indice  order by fecha_creacion desc limit 1) as institucion_manual_text,
        (select split_part(r5.texto_libre,''||'',1) from cpat.respuestas r5  where r5.id_pregunta  = 85 and r.id_procedimiento = r5.id_procedimiento  and r.indice = r5.indice  order by fecha_creacion desc limit 1) as documento_usuarios_text,
        (select split_part(r6.texto_libre,''||'',1) from cpat.respuestas r6  where r6.id_pregunta  = 86 and r.id_procedimiento = r6.id_procedimiento  and r.indice = r6.indice  order by fecha_creacion desc limit 1) as nombre_usuarios_text,
        (select split_part(r7.texto_libre,''||'',1) from cpat.respuestas r7  where r7.id_pregunta  = 88 and r.id_procedimiento = r7.id_procedimiento  and r.indice = r7.indice  order by fecha_creacion desc limit 1) as tipo_manual_text,
        (select split_part(r8.texto_libre,''||'',1) from cpat.respuestas r8  where r8.id_pregunta  = 89 and r.id_procedimiento = r8.id_procedimiento  and r.indice = r8.indice  order by fecha_creacion desc limit 1) as documento_manual_text,
        (select split_part(r9.texto_libre,''||'',1) from cpat.respuestas r9  where r9.id_pregunta  = 90 and r.id_procedimiento = r9.id_procedimiento  and r.indice = r9.indice  order by fecha_creacion desc limit 1) as nombre_manual_text,
        (select split_part(r10.texto_libre,''||'',1) from cpat.respuestas r10 where r10.id_pregunta = 91 and r.id_procedimiento = r10.id_procedimiento and r.indice = r10.indice order by fecha_creacion desc limit 1) as medio_interop_text,
        (select split_part(r11.texto_libre,''||'',1) from cpat.respuestas r11 where r11.id_pregunta = 92 and r.id_procedimiento = r11.id_procedimiento and r.indice = r11.indice order by fecha_creacion desc limit 1) as dato_manual_text,
        (select split_part(r12.texto_libre,''||'',1) from cpat.respuestas r12 where r12.id_pregunta = 93 and r.id_procedimiento = r12.id_procedimiento and r.indice = r12.indice order by fecha_creacion desc limit 1) as institucion_proveedora_text,
        (select split_part(r13.texto_libre,''||'',1) from cpat.respuestas r13 where r13.id_pregunta = 94 and r.id_procedimiento = r13.id_procedimiento and r.indice = r13.indice order by fecha_creacion desc limit 1) as institucion_interopera_text,
        (select split_part(r14.texto_libre,''||'',1) from cpat.respuestas r14 where r14.id_pregunta = 95 and r.id_procedimiento = r14.id_procedimiento and r.indice = r14.indice order by fecha_creacion desc limit 1) as servicio_web_text,
        (select split_part(r15.texto_libre,''||'',1) from cpat.respuestas r15 where r15.id_pregunta = 97 and r.id_procedimiento = r15.id_procedimiento and r.indice = r15.indice order by fecha_creacion desc limit 1) as nombre_servicio_web_text,
        (select split_part(r16.texto_libre,''||'',1) from cpat.respuestas r16 where r16.id_pregunta = 99 and r.id_procedimiento = r16.id_procedimiento and r.indice = r16.indice order by fecha_creacion desc limit 1) as nombre_set_de_datos_text
    from cpat.respuestas r 
    left join cpat.procedimiento_administrativo pa on r.id_procedimiento = pa.id
    left join cpat.instituciones ic on pa.id_institucion = ic.id 
    where pa.activo = true';
    
    if((length(_datos[3]) > 0) and (_datos[3]::integer > 0)) then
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

    _inssql = _inssql || ' and r.id_pregunta in (42,43,84,87,85,86,88,89,90,91,92,93,94,95,97,99) and 
        (select r1.id_alternativa from cpat.respuestas r1  where r1.id_pregunta  = 42 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) = 140
        group by ic.id, ic.codigo, ic.descripcion, ic.grupo_ltd, ic.tipo, pa.codigo_procedimiento, pa.tipo_procedimiento, pa.nombre_proceso_administrativo, pa.estado, 
		pa.codigo_rnt, r.id_procedimiento, r.indice, ic.region, ic.afecta_ley_21180, ic.seguimiento_ltd, ic.clasificacion_bid order by r.id_procedimiento';
          
	--raise notice '%', _inssql;
            
    open cursor1 for execute _inssql;
    fetch cursor1 into _procedimiento;
    while found loop
        
        varReturn := null;
        --raise notice 'id_alternativa: %',_procedimiento.datos_id;
        if(_procedimiento.datos_id = 140) then
                            
            varReturn.codigo_procedimiento := _procedimiento.codigo_procedimiento;
            varReturn.nombre_proceso_administrativo := _procedimiento.nombre_proceso_administrativo;       
            varReturn.datos := _procedimiento.datos_text;
            varReturn.datos := _procedimiento.datos_text;
            varReturn.medios := _procedimiento.medios_text;
            varReturn.institucion_usuarios := _procedimiento.institucion_usuarios_text;
            varReturn.institucion_manual := _procedimiento.institucion_manual_text;
            varReturn.documento_usuarios := _procedimiento.documento_usuarios_text;
            varReturn.nombre_usuarios := _procedimiento.nombre_usuarios_text;
            varReturn.tipo_manual := _procedimiento.tipo_manual_text;
            varReturn.documento_manual := _procedimiento.documento_manual_text;
            varReturn.nombre_manual := _procedimiento.nombre_manual_text;
            varReturn.medio_interop := _procedimiento.medio_interop_text;
            varReturn.dato_manual := _procedimiento.dato_manual_text;
            varReturn.institucion_proveedora := _procedimiento.institucion_proveedora_text;
            varReturn.institucion_interopera := _procedimiento.institucion_interopera_text;
            varReturn.servicio_web := _procedimiento.servicio_web_text;
            varReturn.nombre_servicio_web := _procedimiento.nombre_servicio_web_text;
            varReturn.nombre_set_de_datos := _procedimiento.nombre_set_de_datos_text;
            varReturn.estado_procedimiento := _procedimiento.estado;
            varReturn.id_procedimiento := _procedimiento.id_procedimiento;
            varReturn.codigo_rnt := _procedimiento.codigo_rnt;
            varReturn.codigo_institucion := _procedimiento.codigo;
            varReturn.nombre_institucion := _procedimiento.institucion;
            varReturn.indice := _procedimiento.indice;
            varReturn.region := _procedimiento.region;
            varReturn.grupo_ltd := _procedimiento.grupo_ltd;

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

            select * from cpat.f_estado_interop(_procedimiento.id_procedimiento) into _estado_interop;

            varReturn.estado_interop_id := _estado_interop;
            case
                -- Estado interop
                WHEN _estado_interop = 4 THEN varReturn.estado_interop := 'Interopera electrónicamente a través de la RIE';
                WHEN _estado_interop = 3 THEN varReturn.estado_interop := 'Interopera electrónicamente';
                WHEN _estado_interop = 2 THEN varReturn.estado_interop := 'Interoperabilidad electrónica parcial';
                WHEN _estado_interop = 1 THEN varReturn.estado_interop := 'No interopera electrónicamente';
                else varReturn.estado_interop := null;
            end case;

            /* tipo de registro */
            case
                WHEN _procedimiento.tipo_procedimiento = 'PA' THEN varReturn.tipo_registro := 'Procedimiento administrativo de función común';
                WHEN _procedimiento.tipo_procedimiento = 'PT' THEN varReturn.tipo_registro := 'Procedimiento administrativo de función específica';
                WHEN _procedimiento.tipo_procedimiento = 'TR' THEN varReturn.tipo_registro := 'Otra Tramitación';
                else null;
            end case;

            /* validación de autoridad */
            select * from cpat.f_detecta_cierre(_procedimiento.institucion_id,3) into _validado_autoridad;
            case 
                when _validado_autoridad is true then varReturn.validado_autoridad := 'Sí';
                else varReturn.validado_autoridad := null;
            end case;    

            case 
                when LOWER(_procedimiento.tipo) in ('mun','municipalidad') then varReturn.tipo_institucion := 'Municipalidad';
                else varReturn.tipo_institucion := 'Nivel central';
            end case;
            
            return next varReturn;
                    
        end if;
            
    fetch cursor1 into _procedimiento;
    end loop;
    close cursor1;

exception
    when others then
    _inssql = 'Error grave f_marco_normativo: ' || SQLERRM || ';';
    raise notice '%', _inssql::text;
    
    return next varReturn;
end;
$function$;
    """)


def downgrade():
    # restaura la definición original (CREATE OR REPLACE también elimina el SET de la nueva)
    op.execute(
        """
CREATE OR REPLACE FUNCTION cpat.f_documentos_requeridos(text[])
 RETURNS SETOF cpat.t_documentos_requeridos
 LANGUAGE plpgsql
AS $function$
declare
    varReturn cpat.t_documentos_requeridos;
    _procedimiento RECORD;
    _validado_autoridad boolean;
    _datos alias for $1;
    _inssql varchar := '';
    cursor1 refcursor;
    _estado_interop int4;

    -- Parametros
    --   1 = Nivel central/Municipios (0/1)
    --   2 = id_institucion
    --   2 = id_procedimiento
    /* Ejemplo de como invocar la función */
	--ejecucion general
    -- select * from cpat.f_documentos_requeridos(array['','','']);
    --ejecucion nivel central
    -- select * from cpat.f_documentos_requeridos(array['0','','']);
    -- ejecucion municipal
    -- select * from cpat.f_documentos_requeridos(array['1','','']);
    -- ejecucion por institucion
    -- select * from cpat.f_documentos_requeridos(array['','129','']);
    -- ejecucion por procedimiento
    -- select * from cpat.f_documentos_requeridos(array['','','600']);


    --DROP TYPE cpat.t_documentos_requeridos;
    /*
    CREATE TYPE cpat.t_documentos_requeridos AS (
        codigo_procedimiento varchar(30),
        nombre_proceso_administrativo text,
        datos varchar(30),
        medios text,
        institucion_usuarios text,
        institucion_manual text,
        documento_usuarios text,
        nombre_usuarios text,
        tipo_manual text,
        documento_manual text,
        nombre_manual text,
        medio_interop text,
        dato_manual text,
        institucion_proveedora text,
        institucion_interopera text,
        servicio_web text,
        nombre_servicio_web text,
        nombre_set_de_datos text,
        estado_procedimiento text,
        id_procedimiento int4,
        codigo_rnt varchar(30),
        codigo_institucion varchar(30),
        nombre_institucion text,
        indice int4,
        region varchar(100),
        validado_autoridad varchar(10),
        tipo_registro text,
        grupo_ltd varchar(50),
        tipo_institucion varchar(50),
        estado_interop_id int4,
        estado_interop text
    );
    */

begin
    SET datestyle='ISO, DMY';

    _inssql = 'select
        ic.id as institucion_id, ic.codigo, ic.descripcion as institucion, ic.grupo_ltd, ic.tipo, pa.codigo_procedimiento, pa.tipo_procedimiento,
		pa.nombre_proceso_administrativo, pa.estado, r.id_procedimiento, pa.codigo_rnt, r.indice, ic.region,
		ic.afecta_ley_21180, ic.seguimiento_ltd, ic.clasificacion_bid,
        (select r1.id_alternativa from cpat.respuestas r1  where r1.id_pregunta  = 42 and r.id_procedimiento = r1.id_procedimiento  order by fecha_creacion desc limit 1) as datos_id,
        (select split_part(r1.texto_libre,''||'',1) from cpat.respuestas r1  where r1.id_pregunta  = 42 and r.id_procedimiento = r1.id_procedimiento  order by fecha_creacion desc limit 1) as datos_text,
        (select split_part(r2.texto_libre,''||'',1) from cpat.respuestas r2  where r2.id_pregunta  = 43 and r.id_procedimiento = r2.id_procedimiento  and r.indice = r2.indice  order by fecha_creacion desc limit 1) as medios_text,
        (select split_part(r3.texto_libre,''||'',1) from cpat.respuestas r3  where r3.id_pregunta  = 84 and r.id_procedimiento = r3.id_procedimiento  and r.indice = r3.indice  order by fecha_creacion desc limit 1) as institucion_usuarios_text,
        (select split_part(r4.texto_libre,''||'',1) from cpat.respuestas r4  where r4.id_pregunta  = 87 and r.id_procedimiento = r4.id_procedimiento  and r.indice = r4.indice  order by fecha_creacion desc limit 1) as institucion_manual_text,
        (select split_part(r5.texto_libre,''||'',1) from cpat.respuestas r5  where r5.id_pregunta  = 85 and r.id_procedimiento = r5.id_procedimiento  and r.indice = r5.indice  order by fecha_creacion desc limit 1) as documento_usuarios_text,
        (select split_part(r6.texto_libre,''||'',1) from cpat.respuestas r6  where r6.id_pregunta  = 86 and r.id_procedimiento = r6.id_procedimiento  and r.indice = r6.indice  order by fecha_creacion desc limit 1) as nombre_usuarios_text,
        (select split_part(r7.texto_libre,''||'',1) from cpat.respuestas r7  where r7.id_pregunta  = 88 and r.id_procedimiento = r7.id_procedimiento  and r.indice = r7.indice  order by fecha_creacion desc limit 1) as tipo_manual_text,
        (select split_part(r8.texto_libre,''||'',1) from cpat.respuestas r8  where r8.id_pregunta  = 89 and r.id_procedimiento = r8.id_procedimiento  and r.indice = r8.indice  order by fecha_creacion desc limit 1) as documento_manual_text,
        (select split_part(r9.texto_libre,''||'',1) from cpat.respuestas r9  where r9.id_pregunta  = 90 and r.id_procedimiento = r9.id_procedimiento  and r.indice = r9.indice  order by fecha_creacion desc limit 1) as nombre_manual_text,
        (select split_part(r10.texto_libre,''||'',1) from cpat.respuestas r10 where r10.id_pregunta = 91 and r.id_procedimiento = r10.id_procedimiento and r.indice = r10.indice order by fecha_creacion desc limit 1) as medio_interop_text,
        (select split_part(r11.texto_libre,''||'',1) from cpat.respuestas r11 where r11.id_pregunta = 92 and r.id_procedimiento = r11.id_procedimiento and r.indice = r11.indice order by fecha_creacion desc limit 1) as dato_manual_text,
        (select split_part(r12.texto_libre,''||'',1) from cpat.respuestas r12 where r12.id_pregunta = 93 and r.id_procedimiento = r12.id_procedimiento and r.indice = r12.indice order by fecha_creacion desc limit 1) as institucion_proveedora_text,
        (select split_part(r13.texto_libre,''||'',1) from cpat.respuestas r13 where r13.id_pregunta = 94 and r.id_procedimiento = r13.id_procedimiento and r.indice = r13.indice order by fecha_creacion desc limit 1) as institucion_interopera_text,
        (select split_part(r14.texto_libre,''||'',1) from cpat.respuestas r14 where r14.id_pregunta = 95 and r.id_procedimiento = r14.id_procedimiento and r.indice = r14.indice order by fecha_creacion desc limit 1) as servicio_web_text,
        (select split_part(r15.texto_libre,''||'',1) from cpat.respuestas r15 where r15.id_pregunta = 97 and r.id_procedimiento = r15.id_procedimiento and r.indice = r15.indice order by fecha_creacion desc limit 1) as nombre_servicio_web_text,
        (select split_part(r16.texto_libre,''||'',1) from cpat.respuestas r16 where r16.id_pregunta = 99 and r.id_procedimiento = r16.id_procedimiento and r.indice = r16.indice order by fecha_creacion desc limit 1) as nombre_set_de_datos_text
    from cpat.respuestas r
    left join cpat.procedimiento_administrativo pa on r.id_procedimiento = pa.id
    left join cpat.instituciones ic on pa.id_institucion = ic.id
    where pa.activo = true';

    if((length(_datos[3]) > 0) and (_datos[3]::integer > 0)) then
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

    _inssql = _inssql || ' and r.id_pregunta in (42,43,84,87,85,86,88,89,90,91,92,93,94,95,97,99) and
        (select r1.id_alternativa from cpat.respuestas r1  where r1.id_pregunta  = 42 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) = 140
        group by ic.id, ic.codigo, ic.descripcion, ic.grupo_ltd, ic.tipo, pa.codigo_procedimiento, pa.tipo_procedimiento, pa.nombre_proceso_administrativo, pa.estado,
		pa.codigo_rnt, r.id_procedimiento, r.indice, ic.region, ic.afecta_ley_21180, ic.seguimiento_ltd, ic.clasificacion_bid order by r.id_procedimiento';

	--raise notice '%', _inssql;

    open cursor1 for execute _inssql;
    fetch cursor1 into _procedimiento;
    while found loop

        varReturn := null;
        --raise notice 'id_alternativa: %',_procedimiento.datos_id;
        if(_procedimiento.datos_id = 140) then

            varReturn.codigo_procedimiento := _procedimiento.codigo_procedimiento;
            varReturn.nombre_proceso_administrativo := _procedimiento.nombre_proceso_administrativo;
            varReturn.datos := _procedimiento.datos_text;
            varReturn.datos := _procedimiento.datos_text;
            varReturn.medios := _procedimiento.medios_text;
            varReturn.institucion_usuarios := _procedimiento.institucion_usuarios_text;
            varReturn.institucion_manual := _procedimiento.institucion_manual_text;
            varReturn.documento_usuarios := _procedimiento.documento_usuarios_text;
            varReturn.nombre_usuarios := _procedimiento.nombre_usuarios_text;
            varReturn.tipo_manual := _procedimiento.tipo_manual_text;
            varReturn.documento_manual := _procedimiento.documento_manual_text;
            varReturn.nombre_manual := _procedimiento.nombre_manual_text;
            varReturn.medio_interop := _procedimiento.medio_interop_text;
            varReturn.dato_manual := _procedimiento.dato_manual_text;
            varReturn.institucion_proveedora := _procedimiento.institucion_proveedora_text;
            varReturn.institucion_interopera := _procedimiento.institucion_interopera_text;
            varReturn.servicio_web := _procedimiento.servicio_web_text;
            varReturn.nombre_servicio_web := _procedimiento.nombre_servicio_web_text;
            varReturn.nombre_set_de_datos := _procedimiento.nombre_set_de_datos_text;
            varReturn.estado_procedimiento := _procedimiento.estado;
            varReturn.id_procedimiento := _procedimiento.id_procedimiento;
            varReturn.codigo_rnt := _procedimiento.codigo_rnt;
            varReturn.codigo_institucion := _procedimiento.codigo;
            varReturn.nombre_institucion := _procedimiento.institucion;
            varReturn.indice := _procedimiento.indice;
            varReturn.region := _procedimiento.region;
            varReturn.grupo_ltd := _procedimiento.grupo_ltd;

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

            select * from cpat.f_estado_interop(_procedimiento.id_procedimiento) into _estado_interop;

            varReturn.estado_interop_id := _estado_interop;
            case
                -- Estado interop
                WHEN _estado_interop = 4 THEN varReturn.estado_interop := 'Interopera electrónicamente a través de la RIE';
                WHEN _estado_interop = 3 THEN varReturn.estado_interop := 'Interopera electrónicamente';
                WHEN _estado_interop = 2 THEN varReturn.estado_interop := 'Interoperabilidad electrónica parcial';
                WHEN _estado_interop = 1 THEN varReturn.estado_interop := 'No interopera electrónicamente';
                else varReturn.estado_interop := null;
            end case;

            /* tipo de registro */
            case
                WHEN _procedimiento.tipo_procedimiento = 'PA' THEN varReturn.tipo_registro := 'Procedimiento administrativo de función común';
                WHEN _procedimiento.tipo_procedimiento = 'PT' THEN varReturn.tipo_registro := 'Procedimiento administrativo de función específica';
                WHEN _procedimiento.tipo_procedimiento = 'TR' THEN varReturn.tipo_registro := 'Otra Tramitación';
                else null;
            end case;

            /* validación de autoridad */
            select * from cpat.f_detecta_cierre(_procedimiento.institucion_id,3) into _validado_autoridad;
            case
                when _validado_autoridad is true then varReturn.validado_autoridad := 'Sí';
                else varReturn.validado_autoridad := null;
            end case;

            case
                when LOWER(_procedimiento.tipo) in ('mun','municipalidad') then varReturn.tipo_institucion := 'Municipalidad';
                else varReturn.tipo_institucion := 'Nivel central';
            end case;

            return next varReturn;

        end if;

    fetch cursor1 into _procedimiento;
    end loop;
    close cursor1;

exception
    when others then
    _inssql = 'Error grave f_marco_normativo: ' || SQLERRM || ';';
    raise notice '%', _inssql::text;

    return next varReturn;
end;
$function$;
"""
    )
    op.execute("""DROP FUNCTION public.f_documentos_requeridos_res(_text);""")
