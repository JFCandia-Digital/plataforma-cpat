"""optimiza f_estado_avance

Revision ID: 6a72a07b0f5a
Revises: 71d4ce3d860b
Create Date: 2026-11-05 16:08:58.431988

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "6a72a07b0f5a"
down_revision = "71d4ce3d860b"
branch_labels = None
depends_on = None


def _asegurar_tipo() -> None:
    # El tipo venía del volcado. Alembic no lo creaba: una base vacía lo necesita
    # antes de CREATE FUNCTION ... RETURNS SETOF cpat.t_estado_avance.
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1
                FROM pg_type t
                JOIN pg_namespace n ON n.oid = t.typnamespace
                WHERE n.nspname = 'cpat' AND t.typname = 't_estado_avance'
            ) THEN
                CREATE TYPE cpat.t_estado_avance AS (
                    codigo_ministerio varchar(50),
                    ministerio text,
                    id_institucion int4,
                    codigo_institucion varchar(50),
                    nombre_institucion text,
                    tiene_ctd varchar(50),
                    afecta_ltd varchar(10),
                    seguimiento_ltd text,
                    sigla varchar(50),
                    indicador_transformacion_digital varchar(50),
                    tipo_institucion varchar(50),
                    detalle_tipo_institucion varchar(50),
                    grupo_ltd varchar(50),
                    region varchar(200),
                    tipologia_subdere varchar(50),
                    validado_autoridad varchar(10),
                    fecha_validacion_autoridad text,
                    validado_ctd varchar(10),
                    codigo_seguimiento varchar(50),
                    procedimientos_administrativos int4,
                    otras_tramitaciones int4,
                    total_procedimientos_administrativos_tramitaciones int4,
                    procedimientos_administrativos_digitales int4,
                    otras_tramitaciones_digitales int4,
                    total_procedimientos_administrativos_tramitaciones_digitales int4,
                    porcentaje_pa varchar(30),
                    porcentaje_tr varchar(30),
                    porcentaje_pa_tr varchar(30),
                    estados_periodos json,
                    clasificacion_bid varchar(10)
                );
            END IF;
        END
        $$;
        """
    )


def upgrade():
    _asegurar_tipo()
    op.execute("""
CREATE OR REPLACE FUNCTION cpat.f_estado_avance(text[])
 RETURNS SETOF cpat.t_estado_avance
 LANGUAGE plpgsql
 STABLE
AS $function$
/*
    Estado de avance por institución vigente.

    Parámetros (text[]):
      [1] Año de los períodos que se incluyen en estados_periodos

    Ejemplo:
      select * from cpat.f_estado_avance(array['2025']);
*/
DECLARE
    _anio int := $1[1]::int;
BEGIN
    RETURN QUERY
    WITH inst AS (
        SELECT i.id, i.codigo, i.descripcion, i.sigla, i.codigo_seguimiento, i.afecta_ley_21180,
               i.seguimiento_ltd, i.tipo, i.grupo_ltd, i.region, i.indicador_transformacion_digital,
               i.tipologia_subdere, i.clasificacion_bid, i.ministerio_seguimiento
          FROM cpat.instituciones i
         WHERE i.vigente = true
    ),
    periodo AS (
        SELECT coalesce(
            (SELECT p.id FROM cpat.periodos p WHERE p.fecha_inicio < now() AND p.fecha_fin > now() ORDER BY p.id DESC LIMIT 1),
            (SELECT p.id FROM cpat.periodos p WHERE p.fecha_fin < now() ORDER BY p.id DESC LIMIT 1)) AS id
    ),
    -- validado_ctd / validado_autoridad (antes f_detecta_cierre) y primera validación de la autoridad
    cierre AS (
        SELECT pi.oae_id AS id_institucion,
               bool_or(pi.estado = 4)                                              AS autoridad,
               bool_or(pi.estado = 5 AND pi.periodo_id = (SELECT id FROM periodo)) AS ctd,
               min(pi.fecha_cierre) FILTER (WHERE pi.estado = 4)                   AS fecha_validacion
          FROM cpat.periodos_instituciones pi
         WHERE pi.oae_id IN (SELECT id FROM inst)
         GROUP BY pi.oae_id
    ),
    ctd AS (
        SELECT DISTINCT uip.oae_id
          FROM cpat.usuarios_instituciones_perfiles uip
         WHERE uip.perfil_id = 2
    ),
    estad AS (
        SELECT pa.id_institucion,
               sum(CASE WHEN pa.tipo_procedimiento IN ('PA','PT')      THEN 1 ELSE 0 END) AS procedimientos,
               sum(CASE WHEN pa.tipo_procedimiento IN ('TR')           THEN 1 ELSE 0 END) AS tramitaciones,
               sum(CASE WHEN pa.tipo_procedimiento IN ('PA','PT','TR') THEN 1 ELSE 0 END) AS total,
               sum(CASE WHEN pa.tipo_procedimiento IN ('PA','PT')      AND pa.digital = true THEN 1 ELSE 0 END) AS procedimientos_dig,
               sum(CASE WHEN pa.tipo_procedimiento IN ('TR')           AND pa.digital = true THEN 1 ELSE 0 END) AS tramitaciones_dig,
               sum(CASE WHEN pa.tipo_procedimiento IN ('PA','PT','TR') AND pa.digital = true THEN 1 ELSE 0 END) AS total_dig
          FROM cpat.procedimiento_administrativo pa
         WHERE pa.activo = true
           AND pa.estado IN ('Completado','Pendiente')
           AND pa.id_institucion IN (SELECT id FROM inst)
         GROUP BY pa.id_institucion
    ),
    periodos_anio AS (
        SELECT p.id, p.nombre, p.fecha_inicio
          FROM cpat.periodos p
         WHERE EXTRACT(YEAR FROM p.fecha_inicio) = _anio
    )
    SELECT
        m.codigo::varchar(50)                                                    AS codigo_ministerio,
        m.descripcion::text                                                      AS ministerio,
        i.id::int                                                                AS id_institucion,
        i.codigo::varchar(50)                                                    AS codigo_institucion,
        i.descripcion::text                                                      AS nombre_institucion,
        (CASE WHEN ctd.oae_id IS NULL THEN '' ELSE 'Sí' END)::varchar(50)        AS tiene_ctd,
        (CASE i.afecta_ley_21180 WHEN '0' THEN 'No' WHEN '1' THEN 'Sí' END)::varchar(10) AS afecta_ltd,
        (CASE i.seguimiento_ltd
            WHEN '0' THEN 'No'
            WHEN '1' THEN 'Sí'
            WHEN '2' THEN 'Sí, Seguimiento Corfo'
            WHEN '3' THEN 'Sí, Seguimiento Hospitales'
            WHEN '4' THEN 'Sí, Voluntario' END)::text                           AS seguimiento_ltd,
        i.sigla::varchar(50)                                                     AS sigla,
        (CASE WHEN i.indicador_transformacion_digital IS TRUE THEN 'Sí' END)::varchar(50) AS indicador_transformacion_digital,
        (CASE WHEN lower(i.tipo) IN ('mun','municipalidad') THEN 'Municipalidad' ELSE 'Nivel central' END)::varchar(50) AS tipo_institucion,
        i.tipo::varchar(50)                                                      AS detalle_tipo_institucion,
        i.grupo_ltd::varchar(50)                                                 AS grupo_ltd,
        i.region::varchar(200)                                                   AS region,
        i.tipologia_subdere::varchar(50)                                         AS tipologia_subdere,
        (CASE WHEN c.autoridad THEN 'Sí' END)::varchar(10)                       AS validado_autoridad,
        to_char(c.fecha_validacion, 'dd-mm-yyyy HH24:MI')::text                  AS fecha_validacion_autoridad,
        (CASE WHEN c.ctd THEN 'Sí' END)::varchar(10)                             AS validado_ctd,
        i.codigo_seguimiento::varchar(50)                                        AS codigo_seguimiento,
        e.procedimientos::int, e.tramitaciones::int, e.total::int,
        e.procedimientos_dig::int, e.tramitaciones_dig::int, e.total_dig::int,
        -- se mantiene la división entera de la versión original
        (CASE WHEN e.procedimientos_dig > 0 THEN round((e.procedimientos_dig * 100) / e.procedimientos, 2)::text ELSE '0' END)::varchar(30) AS porcentaje_pa,
        (CASE WHEN e.tramitaciones_dig  > 0 THEN round((e.tramitaciones_dig  * 100) / e.tramitaciones,  2)::text ELSE '0' END)::varchar(30) AS porcentaje_tr,
        (CASE WHEN e.total_dig          > 0 THEN round((e.total_dig          * 100) / e.total,          2)::text ELSE '0' END)::varchar(30) AS porcentaje_pa_tr,
        ep.estados_periodos,
        (CASE WHEN i.clasificacion_bid IS TRUE THEN 'Sí' END)::varchar(10)       AS clasificacion_bid
      FROM inst i
      LEFT JOIN cpat.instituciones m
             ON m.id = CASE WHEN i.ministerio_seguimiento ~ '^[0-9]+$' THEN i.ministerio_seguimiento::int END
      LEFT JOIN ctd      ON ctd.oae_id = i.id
      LEFT JOIN cierre c ON c.id_institucion = i.id
      LEFT JOIN estad e  ON e.id_institucion = i.id
      -- períodos del año (del más reciente al más antiguo) con el estado de la institución en cada uno
      LEFT JOIN LATERAL (
            SELECT json_agg(tb ORDER BY x.fecha_inicio DESC, x.id DESC) AS estados_periodos
              FROM (SELECT pa.id, pa.fecha_inicio, pa.nombre,
                           to_char(pi.fecha_cierre, 'dd-mm-yyyy HH24:MI') AS fecha_cierre,
                           est.estado
                      FROM periodos_anio pa
                      LEFT JOIN cpat.periodos_instituciones pi ON pi.periodo_id = pa.id AND pi.oae_id = i.id
                      LEFT JOIN cpat.estado_periodos est       ON est.id = pi.estado) x
             CROSS JOIN LATERAL (SELECT x.id, x.nombre AS periodo, x.fecha_cierre, x.estado) tb
           ) ep ON true
     ORDER BY i.descripcion ASC, i.id;
END;
$function$;
    """)

    op.execute("""
CREATE OR REPLACE FUNCTION public.f_estado_avance_res(text[])
 RETURNS SETOF cpat.t_estado_avance
 LANGUAGE plpgsql
AS $function$
declare
    varReturn cpat.t_estado_avance;
    _institucion RECORD;
    _estadisticas RECORD;
	_fecha_validacion RECORD;
    _estados_periodos JSON;
    _tiene_ctd integer;
    _validado_ctd boolean;	
    _validado_autoridad boolean;
    _datos alias for $1;
    _inssql varchar := '';
    _persql varchar := '';
    cursor1 refcursor;
    cursor2 refcursor;
	_ministerio RECORD;

    -- Parametros
    --   1 = Año a consultar
    /* Ejemplo de como invocar la función */
    -- select * from cpat.f_estado_avance(array['2025']);
    
    -- DROP TYPE cpat.t_estado_avance;
    /*
    CREATE TYPE cpat.t_estado_avance AS (
        codigo_ministerio varchar(50),
        ministerio text,
        id_institucion int4,
        codigo_institucion varchar(50),
        nombre_institucion text,
        tiene_ctd varchar(50),
        afecta_ltd varchar(10),
        seguimiento_ltd text,
        sigla varchar(50),
        indicador_transformacion_digital varchar(50),
        tipo_institucion varchar(50),
        detalle_tipo_institucion varchar(50),
        grupo_ltd varchar(50),
        region varchar(200),
        tipologia_subdere varchar(50),
        validado_autoridad varchar(10),
        fecha_validacion_autoridad text,
        validado_ctd varchar(10),
        codigo_seguimiento varchar(50),
        procedimientos_administrativos int4,
        otras_tramitaciones int4,
        total_procedimientos_administrativos_tramitaciones int4,
        procedimientos_administrativos_digitales int4,
        otras_tramitaciones_digitales int4,
        total_procedimientos_administrativos_tramitaciones_digitales int4,
        porcentaje_pa varchar(30),
        porcentaje_tr varchar(30),
        porcentaje_pa_tr varchar(30),
        estados_periodos json,
        clasificacion_bid varchar(10)
    );
    */
    
    begin
        SET datestyle='ISO, DMY';

        --raise notice 'datos %',_datos[1];
        _inssql = 'select i.id, i.codigo, i.descripcion, i.sigla, i.codigo_seguimiento, i.afecta_ley_21180, 
                i.seguimiento_ltd, i.tipo, i.grupo_ltd, i.region, i.indicador_transformacion_digital, 
				i.tipologia_subdere, i.clasificacion_bid, i.ministerio_seguimiento
                from cpat.instituciones i where i.vigente = true order by i.descripcion asc';
            
        --raise notice 'sql: %',_inssql;
                
        open cursor1 for execute _inssql;
        fetch cursor1 into _institucion;
        while found loop
            --raise notice 'institucion id: %',_institucion.id;
            _estados_periodos := null;
            _tiene_ctd := 0;
            varReturn := null;               
            varReturn.id_institucion := _institucion.id;
            varReturn.codigo_institucion := _institucion.codigo;
            varReturn.nombre_institucion := _institucion.descripcion;
            varReturn.sigla := _institucion.sigla;
            varReturn.codigo_seguimiento := _institucion.codigo_seguimiento;
            varReturn.detalle_tipo_institucion := _institucion.tipo;
            varReturn.grupo_ltd := _institucion.grupo_ltd;
            varReturn.region := _institucion.region;
            varReturn.tipologia_subdere := _institucion.tipologia_subdere;

		IF _institucion.ministerio_seguimiento ~ '^[0-9]+$' THEN 
			select m.codigo, m.descripcion from cpat.instituciones m where m.id = _institucion.ministerio_seguimiento::int into _ministerio;

        	varReturn.codigo_ministerio := _ministerio.codigo;
        	varReturn.ministerio := _ministerio.descripcion;
		END IF;

            case 
                when _institucion.clasificacion_bid is true then varReturn.clasificacion_bid := 'Sí';
                else varReturn.clasificacion_bid := null;
            end case;

            select count(1) from cpat.usuarios_instituciones_perfiles uip where uip.perfil_id = 2 and uip.oae_id = _institucion.id into _tiene_ctd;
            if (_tiene_ctd = 0) then
                varReturn.tiene_ctd := '';
            else
                varReturn.tiene_ctd := 'Sí';
            end if;

            case 
                when _institucion.indicador_transformacion_digital is true then varReturn.indicador_transformacion_digital := 'Sí';
                else varReturn.indicador_transformacion_digital := null;
            end case;

            case 
                when _institucion.afecta_ley_21180 = '0' then varReturn.afecta_ltd := 'No';
                when _institucion.afecta_ley_21180 = '1' then varReturn.afecta_ltd := 'Sí';
                else varReturn.afecta_ltd := null;
            end case;
        
            case 
                when _institucion.seguimiento_ltd = '0' then varReturn.seguimiento_ltd := 'No';
                when _institucion.seguimiento_ltd = '1' then varReturn.seguimiento_ltd := 'Sí';
                when _institucion.seguimiento_ltd = '2' then varReturn.seguimiento_ltd := 'Sí, Seguimiento Corfo';
                when _institucion.seguimiento_ltd = '3' then varReturn.seguimiento_ltd := 'Sí, Seguimiento Hospitales';
				when _institucion.seguimiento_ltd = '4' then varReturn.seguimiento_ltd := 'Sí, Voluntario';
                else varReturn.seguimiento_ltd := null;
            end case;
        
            case 
                when LOWER(_institucion.tipo) in ('mun','municipalidad') then varReturn.tipo_institucion := 'Municipalidad';
                else varReturn.tipo_institucion := 'Nivel central';
            end case;

            select * from cpat.f_detecta_cierre(_institucion.id,2) into _validado_ctd;	
            --raise notice '_validado_ctd: %',_validado_ctd;
            case 
                when _validado_ctd is true then varReturn.validado_ctd := 'Sí';
                else varReturn.validado_ctd := null;
            end case;

            select * from cpat.f_detecta_cierre(_institucion.id,3) into _validado_autoridad;
            --raise notice '_validado_autoridad: %',_validado_autoridad;
            case 
                when _validado_autoridad is true then varReturn.validado_autoridad := 'Sí';
                else varReturn.validado_autoridad := null;
            end case;

			select * from cpat.periodos_instituciones pi2 where pi2.estado = 4 and pi2.oae_id = _institucion.id order by pi2.fecha_cierre asc limit 1 
			into _fecha_validacion;

			
			case 
                when _fecha_validacion.fecha_cierre is not null then 
					varReturn.fecha_validacion_autoridad := TO_CHAR(_fecha_validacion.fecha_cierre::timestamp, 'dd-mm-yyyy HH24:MI');
                else varReturn.fecha_validacion_autoridad := null;
            end case;
			
            
            select
                SUM (CASE WHEN pa.tipo_procedimiento in ('PA','PT') THEN 1 ELSE 0 END ) as procedimientos,
                SUM (CASE WHEN pa.tipo_procedimiento in ('TR')THEN 1 ELSE 0 END) as tramitaciones,
                SUM (CASE WHEN pa.tipo_procedimiento in ('PA','PT','TR') THEN 1 ELSE 0 END) as total_procedimientos_tramitaciones,
                SUM (CASE WHEN (pa.tipo_procedimiento in ('PA','PT')) and (pa.digital = true) THEN 1 ELSE 0 END) as procedimientos_digitales,
                SUM (CASE WHEN (pa.tipo_procedimiento in ('TR')) and (pa.digital = true) THEN 1 ELSE 0 END) as tramitaciones_digitales,
                SUM (CASE WHEN (pa.tipo_procedimiento in ('PA','PT','TR')) and (pa.digital = true) THEN 1 ELSE 0 END) as total_procedimientos_tramitaciones_digitales
            from cpat.procedimiento_administrativo pa 
            where pa.activo = true AND pa.estado in ('Completado','Pendiente') 
            and pa.id_institucion = _institucion.id into _estadisticas;
            
            --raise notice 'cifras: %',_estadisticas;
            varReturn.procedimientos_administrativos := _estadisticas.procedimientos;
            varReturn.otras_tramitaciones := _estadisticas.tramitaciones;
            varReturn.total_procedimientos_administrativos_tramitaciones := _estadisticas.total_procedimientos_tramitaciones;
            varReturn.procedimientos_administrativos_digitales := _estadisticas.procedimientos_digitales;
            varReturn.otras_tramitaciones_digitales := _estadisticas.tramitaciones_digitales;
            varReturn.total_procedimientos_administrativos_tramitaciones_digitales := _estadisticas.total_procedimientos_tramitaciones_digitales;
        
            if (_estadisticas.procedimientos_digitales > 0) then
                varReturn.porcentaje_pa := ROUND(((_estadisticas.procedimientos_digitales * 100) / _estadisticas.procedimientos), 2);
            else
                varReturn.porcentaje_pa := 0;
            end if;
        
            if (_estadisticas.tramitaciones_digitales > 0) then
                varReturn.porcentaje_tr := ROUND(((_estadisticas.tramitaciones_digitales * 100)/_estadisticas.tramitaciones), 2);
            else
                varReturn.porcentaje_tr := 0;
            end if;
        
            if (_estadisticas.total_procedimientos_tramitaciones_digitales > 0) then
                varReturn.porcentaje_pa_tr := ROUND(((_estadisticas.total_procedimientos_tramitaciones_digitales * 100)/_estadisticas.total_procedimientos_tramitaciones), 2);
            else
                varReturn.porcentaje_pa_tr := 0;
            end if;
        
            select json_agg(tb1) from (select 
	                p.id,
	                p.nombre as periodo,
	                TO_CHAR(pi.fecha_cierre::timestamp, 'dd-mm-yyyy HH24:MI') as fecha_cierre, 
	                ep.estado
	            from cpat.periodos_instituciones pi
	            right outer join  cpat.periodos p on pi.periodo_id = p.id and pi.oae_id = _institucion.id
	            left join cpat.estado_periodos ep on pi.estado = ep.id
				where EXTRACT(YEAR FROM p.fecha_inicio) = _datos[1]::INTEGER
			) tb1 into _estados_periodos;

            varReturn.estados_periodos := _estados_periodos;

            return next varReturn;
                    
        fetch cursor1 into _institucion;
        end loop;
        close cursor1;

exception
    when others then
    _inssql = 'Error grave f_estado_avance: ' || SQLERRM || ';';
    raise notice '%', _inssql::text;
        
        return next varReturn;
    end;
$function$;
    """)


def downgrade():
    op.execute("""DROP FUNCTION public.f_estado_avance_res(_text);""")
    op.execute("""
CREATE OR REPLACE FUNCTION cpat.f_estado_avance(text[])
 RETURNS SETOF cpat.t_estado_avance
 LANGUAGE plpgsql
AS $function$
declare
    varReturn cpat.t_estado_avance;
    _institucion RECORD;
    _estadisticas RECORD;
	_fecha_validacion RECORD;
    _estados_periodos JSON;
    _tiene_ctd integer;
    _validado_ctd boolean;	
    _validado_autoridad boolean;
    _datos alias for $1;
    _inssql varchar := '';
    _persql varchar := '';
    cursor1 refcursor;
    cursor2 refcursor;
	_ministerio RECORD;

    -- Parametros
    --   1 = Año a consultar
    /* Ejemplo de como invocar la función */
    -- select * from cpat.f_estado_avance(array['2025']);
    
    -- DROP TYPE cpat.t_estado_avance;
    /*
    CREATE TYPE cpat.t_estado_avance AS (
        codigo_ministerio varchar(50),
        ministerio text,
        id_institucion int4,
        codigo_institucion varchar(50),
        nombre_institucion text,
        tiene_ctd varchar(50),
        afecta_ltd varchar(10),
        seguimiento_ltd text,
        sigla varchar(50),
        indicador_transformacion_digital varchar(50),
        tipo_institucion varchar(50),
        detalle_tipo_institucion varchar(50),
        grupo_ltd varchar(50),
        region varchar(200),
        tipologia_subdere varchar(50),
        validado_autoridad varchar(10),
        fecha_validacion_autoridad text,
        validado_ctd varchar(10),
        codigo_seguimiento varchar(50),
        procedimientos_administrativos int4,
        otras_tramitaciones int4,
        total_procedimientos_administrativos_tramitaciones int4,
        procedimientos_administrativos_digitales int4,
        otras_tramitaciones_digitales int4,
        total_procedimientos_administrativos_tramitaciones_digitales int4,
        porcentaje_pa varchar(30),
        porcentaje_tr varchar(30),
        porcentaje_pa_tr varchar(30),
        estados_periodos json,
        clasificacion_bid varchar(10)
    );
    */
    
    begin
        SET datestyle='ISO, DMY';

        --raise notice 'datos %',_datos[1];
        _inssql = 'select i.id, i.codigo, i.descripcion, i.sigla, i.codigo_seguimiento, i.afecta_ley_21180, 
                i.seguimiento_ltd, i.tipo, i.grupo_ltd, i.region, i.indicador_transformacion_digital, 
				i.tipologia_subdere, i.clasificacion_bid, i.ministerio_seguimiento
                from cpat.instituciones i where i.vigente = true order by i.descripcion asc';
            
        --raise notice 'sql: %',_inssql;
                
        open cursor1 for execute _inssql;
        fetch cursor1 into _institucion;
        while found loop
            --raise notice 'institucion id: %',_institucion.id;
            _estados_periodos := null;
            _tiene_ctd := 0;
            varReturn := null;               
            varReturn.id_institucion := _institucion.id;
            varReturn.codigo_institucion := _institucion.codigo;
            varReturn.nombre_institucion := _institucion.descripcion;
            varReturn.sigla := _institucion.sigla;
            varReturn.codigo_seguimiento := _institucion.codigo_seguimiento;
            varReturn.detalle_tipo_institucion := _institucion.tipo;
            varReturn.grupo_ltd := _institucion.grupo_ltd;
            varReturn.region := _institucion.region;
            varReturn.tipologia_subdere := _institucion.tipologia_subdere;

		IF _institucion.ministerio_seguimiento ~ '^[0-9]+$' THEN 
			select m.codigo, m.descripcion from cpat.instituciones m where m.id = _institucion.ministerio_seguimiento::int into _ministerio;

        	varReturn.codigo_ministerio := _ministerio.codigo;
        	varReturn.ministerio := _ministerio.descripcion;
		END IF;

            case 
                when _institucion.clasificacion_bid is true then varReturn.clasificacion_bid := 'Sí';
                else varReturn.clasificacion_bid := null;
            end case;

            select count(1) from cpat.usuarios_instituciones_perfiles uip where uip.perfil_id = 2 and uip.oae_id = _institucion.id into _tiene_ctd;
            if (_tiene_ctd = 0) then
                varReturn.tiene_ctd := '';
            else
                varReturn.tiene_ctd := 'Sí';
            end if;

            case 
                when _institucion.indicador_transformacion_digital is true then varReturn.indicador_transformacion_digital := 'Sí';
                else varReturn.indicador_transformacion_digital := null;
            end case;

            case 
                when _institucion.afecta_ley_21180 = '0' then varReturn.afecta_ltd := 'No';
                when _institucion.afecta_ley_21180 = '1' then varReturn.afecta_ltd := 'Sí';
                else varReturn.afecta_ltd := null;
            end case;
        
            case 
                when _institucion.seguimiento_ltd = '0' then varReturn.seguimiento_ltd := 'No';
                when _institucion.seguimiento_ltd = '1' then varReturn.seguimiento_ltd := 'Sí';
                when _institucion.seguimiento_ltd = '2' then varReturn.seguimiento_ltd := 'Sí, Seguimiento Corfo';
                when _institucion.seguimiento_ltd = '3' then varReturn.seguimiento_ltd := 'Sí, Seguimiento Hospitales';
				when _institucion.seguimiento_ltd = '4' then varReturn.seguimiento_ltd := 'Sí, Voluntario';
                else varReturn.seguimiento_ltd := null;
            end case;
        
            case 
                when LOWER(_institucion.tipo) in ('mun','municipalidad') then varReturn.tipo_institucion := 'Municipalidad';
                else varReturn.tipo_institucion := 'Nivel central';
            end case;

            select * from cpat.f_detecta_cierre(_institucion.id,2) into _validado_ctd;	
            --raise notice '_validado_ctd: %',_validado_ctd;
            case 
                when _validado_ctd is true then varReturn.validado_ctd := 'Sí';
                else varReturn.validado_ctd := null;
            end case;

            select * from cpat.f_detecta_cierre(_institucion.id,3) into _validado_autoridad;
            --raise notice '_validado_autoridad: %',_validado_autoridad;
            case 
                when _validado_autoridad is true then varReturn.validado_autoridad := 'Sí';
                else varReturn.validado_autoridad := null;
            end case;

			select * from cpat.periodos_instituciones pi2 where pi2.estado = 4 and pi2.oae_id = _institucion.id order by pi2.fecha_cierre asc limit 1 
			into _fecha_validacion;

			
			case 
                when _fecha_validacion.fecha_cierre is not null then 
					varReturn.fecha_validacion_autoridad := TO_CHAR(_fecha_validacion.fecha_cierre::timestamp, 'dd-mm-yyyy HH24:MI');
                else varReturn.fecha_validacion_autoridad := null;
            end case;
			
            
            select
                SUM (CASE WHEN pa.tipo_procedimiento in ('PA','PT') THEN 1 ELSE 0 END ) as procedimientos,
                SUM (CASE WHEN pa.tipo_procedimiento in ('TR')THEN 1 ELSE 0 END) as tramitaciones,
                SUM (CASE WHEN pa.tipo_procedimiento in ('PA','PT','TR') THEN 1 ELSE 0 END) as total_procedimientos_tramitaciones,
                SUM (CASE WHEN (pa.tipo_procedimiento in ('PA','PT')) and (pa.digital = true) THEN 1 ELSE 0 END) as procedimientos_digitales,
                SUM (CASE WHEN (pa.tipo_procedimiento in ('TR')) and (pa.digital = true) THEN 1 ELSE 0 END) as tramitaciones_digitales,
                SUM (CASE WHEN (pa.tipo_procedimiento in ('PA','PT','TR')) and (pa.digital = true) THEN 1 ELSE 0 END) as total_procedimientos_tramitaciones_digitales
            from cpat.procedimiento_administrativo pa 
            where pa.activo = true AND pa.estado in ('Completado','Pendiente') 
            and pa.id_institucion = _institucion.id into _estadisticas;
            
            --raise notice 'cifras: %',_estadisticas;
            varReturn.procedimientos_administrativos := _estadisticas.procedimientos;
            varReturn.otras_tramitaciones := _estadisticas.tramitaciones;
            varReturn.total_procedimientos_administrativos_tramitaciones := _estadisticas.total_procedimientos_tramitaciones;
            varReturn.procedimientos_administrativos_digitales := _estadisticas.procedimientos_digitales;
            varReturn.otras_tramitaciones_digitales := _estadisticas.tramitaciones_digitales;
            varReturn.total_procedimientos_administrativos_tramitaciones_digitales := _estadisticas.total_procedimientos_tramitaciones_digitales;
        
            if (_estadisticas.procedimientos_digitales > 0) then
                varReturn.porcentaje_pa := ROUND(((_estadisticas.procedimientos_digitales * 100) / _estadisticas.procedimientos), 2);
            else
                varReturn.porcentaje_pa := 0;
            end if;
        
            if (_estadisticas.tramitaciones_digitales > 0) then
                varReturn.porcentaje_tr := ROUND(((_estadisticas.tramitaciones_digitales * 100)/_estadisticas.tramitaciones), 2);
            else
                varReturn.porcentaje_tr := 0;
            end if;
        
            if (_estadisticas.total_procedimientos_tramitaciones_digitales > 0) then
                varReturn.porcentaje_pa_tr := ROUND(((_estadisticas.total_procedimientos_tramitaciones_digitales * 100)/_estadisticas.total_procedimientos_tramitaciones), 2);
            else
                varReturn.porcentaje_pa_tr := 0;
            end if;
        
            select json_agg(tb1) from (select 
	                p.id,
	                p.nombre as periodo,
	                TO_CHAR(pi.fecha_cierre::timestamp, 'dd-mm-yyyy HH24:MI') as fecha_cierre, 
	                ep.estado
	            from cpat.periodos_instituciones pi
	            right outer join  cpat.periodos p on pi.periodo_id = p.id and pi.oae_id = _institucion.id
	            left join cpat.estado_periodos ep on pi.estado = ep.id
				where EXTRACT(YEAR FROM p.fecha_inicio) = _datos[1]::INTEGER
			) tb1 into _estados_periodos;

            varReturn.estados_periodos := _estados_periodos;

            return next varReturn;
                    
        fetch cursor1 into _institucion;
        end loop;
        close cursor1;

exception
    when others then
    _inssql = 'Error grave f_estado_avance: ' || SQLERRM || ';';
    raise notice '%', _inssql::text;
        
        return next varReturn;
    end;
$function$;
    """)
