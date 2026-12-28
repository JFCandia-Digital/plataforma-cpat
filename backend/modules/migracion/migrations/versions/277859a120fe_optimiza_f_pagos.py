"""optimiza f_pagos

Reemplaza cpat.f_pagos por una versión basada en conjuntos: sin cursor, sin SQL armado por
concatenación, sin subconsultas correlacionadas por respuesta ni llamadas a f_detecta_cierre.
Misma firma, mismas filas y mismo orden.

Revision ID: 277859a120fe
Revises: 6a72a07b0f5a
Create Date: 2026-11-05 16:22:07.169136

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "277859a120fe"
down_revision = "6a72a07b0f5a"
branch_labels = None
depends_on = None


def _asegurar_tipo() -> None:
    # El tipo venía del volcado. Alembic no lo creaba: una base vacía lo necesita
    # antes de CREATE FUNCTION ... RETURNS SETOF cpat.t_pagos.
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1
                FROM pg_type t
                JOIN pg_namespace n ON n.oid = t.typnamespace
                WHERE n.nspname = 'cpat' AND t.typname = 't_pagos'
            ) THEN
                CREATE TYPE cpat.t_pagos AS (
                    codigo_procedimiento varchar(30),
                    nombre_proceso_administrativo text,
                    pago_asociado text,
                    tipo_moneda text,
                    monto text,
                    estado_procedimiento text,
                    id_procedimiento int4,
                    codigo_rnt varchar(30),
                    codigo_institucion varchar(30),
                    nombre_institucion text,
                    region varchar(100),
                    validado_autoridad varchar(10),
                    tipo_registro text,
                    grupo_ltd varchar(50),
                    clasificacion_bid varchar(10),
                    afecta_ltd varchar(10),
                    seguimiento_ltd text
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
CREATE OR REPLACE FUNCTION cpat.f_pagos(text[])
 RETURNS SETOF cpat.t_pagos
 LANGUAGE plpgsql
 STABLE
 SET plan_cache_mode = force_custom_plan   -- plan por llamada: los filtros cambian mucho el volumen
AS $function$
/*
    Pagos asociados a procedimientos activos: una fila por cada pago (índice) declarado.
    Solo procedimientos cuya última respuesta a la pregunta 15 es 61 (Sí) o 166 (En algunos casos).

    Parámetros (text[]), con precedencia 3 > 2 > 1:
      [1] Nivel: '0' = nivel central, '1' = municipios
      [2] id_institucion
      [3] id_procedimiento

    Ejemplos:
      select * from cpat.f_pagos(array['','','']);      -- general
      select * from cpat.f_pagos(array['0','','']);     -- nivel central
      select * from cpat.f_pagos(array['1','','']);     -- municipal
      select * from cpat.f_pagos(array['','129','']);   -- por institución
      select * from cpat.f_pagos(array['','','626']);   -- por procedimiento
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
        SELECT pa.id, pa.codigo_procedimiento, pa.tipo_procedimiento, pa.nombre_proceso_administrativo,
               pa.estado, pa.codigo_rnt,
               ic.id AS institucion_id, ic.codigo, ic.descripcion AS institucion, ic.grupo_ltd,
               ic.afecta_ley_21180, ic.seguimiento_ltd, ic.clasificacion_bid, ic.region
          FROM cpat.procedimiento_administrativo pa
          LEFT JOIN cpat.instituciones ic ON ic.id = pa.id_institucion
         WHERE pa.activo = true
           AND (_id_proc IS NULL OR pa.id = _id_proc)
           AND (_id_inst IS NULL OR ic.id = _id_inst)
           AND (_nivel IS NULL
                OR (_nivel = 0 AND lower(ic.tipo) NOT IN ('mun','municipalidad'))
                OR (_nivel <> 0 AND lower(ic.tipo) IN ('mun','municipalidad')))
    ),
    -- última respuesta a la pregunta 15 (pago asociado)
    p15 AS (
        SELECT DISTINCT ON (r.id_procedimiento)
               r.id_procedimiento, r.id_alternativa, split_part(r.texto_libre, '||', 1) AS texto
          FROM cpat.respuestas r
         WHERE r.id_pregunta = 15 AND r.id_procedimiento IN (SELECT id FROM base)
         ORDER BY r.id_procedimiento, r.fecha_creacion DESC, r.id DESC
    ),
    con_pago AS (
        SELECT * FROM p15 WHERE id_alternativa IN (166, 61)
    ),
    -- un pago por cada índice presente en las preguntas 15, 16 o 17
    indices AS (
        SELECT DISTINCT r.id_procedimiento, r.indice
          FROM cpat.respuestas r
         WHERE r.id_pregunta IN (15, 16, 17) AND r.id_procedimiento IN (SELECT id_procedimiento FROM con_pago)
    ),
    -- última respuesta por índice: tipo de moneda (16) y monto (17)
    moneda AS (
        SELECT DISTINCT ON (r.id_procedimiento, r.indice)
               r.id_procedimiento, r.indice, split_part(r.texto_libre, '||', 1) AS texto
          FROM cpat.respuestas r
         WHERE r.id_pregunta = 16 AND r.id_procedimiento IN (SELECT id_procedimiento FROM con_pago)
         ORDER BY r.id_procedimiento, r.indice, r.fecha_creacion DESC, r.id DESC
    ),
    monto AS (
        SELECT DISTINCT ON (r.id_procedimiento, r.indice)
               r.id_procedimiento, r.indice, split_part(r.texto_libre, '||', 1) AS texto
          FROM cpat.respuestas r
         WHERE r.id_pregunta = 17 AND r.id_procedimiento IN (SELECT id_procedimiento FROM con_pago)
         ORDER BY r.id_procedimiento, r.indice, r.fecha_creacion DESC, r.id DESC
    ),
    -- validado_autoridad (antes f_detecta_cierre(..., 3)): aprobado por la autoridad en algún período
    autoridad AS (
        SELECT DISTINCT pi.oae_id
          FROM cpat.periodos_instituciones pi
         WHERE pi.estado = 4 AND pi.oae_id IN (SELECT institucion_id FROM base)
    )
    SELECT
        b.codigo_procedimiento::varchar(30)                              AS codigo_procedimiento,
        b.nombre_proceso_administrativo::text                            AS nombre_proceso_administrativo,
        cp.texto::text                                                   AS pago_asociado,
        mo.texto::text                                                   AS tipo_moneda,
        mt.texto::text                                                   AS monto,
        b.estado::text                                                   AS estado_procedimiento,
        b.id::int                                                        AS id_procedimiento,
        b.codigo_rnt::varchar(30)                                        AS codigo_rnt,
        b.codigo::varchar(30)                                            AS codigo_institucion,
        b.institucion::text                                              AS nombre_institucion,
        b.region::varchar(100)                                           AS region,
        (CASE WHEN au.oae_id IS NOT NULL THEN 'Sí' END)::varchar(10)     AS validado_autoridad,
        (CASE b.tipo_procedimiento
            WHEN 'PA' THEN 'Procedimiento administrativo de función común'
            WHEN 'PT' THEN 'Procedimiento administrativo de función específica'
            WHEN 'TR' THEN 'Otra Tramitación' END)::text                AS tipo_registro,
        b.grupo_ltd::varchar(50)                                         AS grupo_ltd,
        (CASE WHEN b.clasificacion_bid IS TRUE THEN 'Sí' END)::varchar(10) AS clasificacion_bid,
        (CASE b.afecta_ley_21180 WHEN '0' THEN 'No' WHEN '1' THEN 'Sí' END)::varchar(10) AS afecta_ltd,
        (CASE b.seguimiento_ltd
            WHEN '0' THEN 'No'
            WHEN '1' THEN 'Sí'
            WHEN '2' THEN 'Sí, Seguimiento Corfo'
            WHEN '3' THEN 'Sí, Seguimiento Hospitales'
            WHEN '4' THEN 'Sí, Voluntario' END)::text                   AS seguimiento_ltd
      FROM indices ix
      JOIN base b          ON b.id = ix.id_procedimiento
      JOIN con_pago cp     ON cp.id_procedimiento = ix.id_procedimiento
      LEFT JOIN moneda mo  ON mo.id_procedimiento = ix.id_procedimiento AND mo.indice = ix.indice
      LEFT JOIN monto mt   ON mt.id_procedimiento = ix.id_procedimiento AND mt.indice = ix.indice
      LEFT JOIN autoridad au ON au.oae_id = b.institucion_id
     ORDER BY b.id, ix.indice;
END;
$function$;
"""
    )
    op.execute(
        """
CREATE OR REPLACE FUNCTION public.f_pagos_res(text[])
 RETURNS SETOF cpat.t_pagos
 LANGUAGE plpgsql
AS $function$
declare
    varReturn cpat.t_pagos;
    _procedimiento RECORD;
    _validado_autoridad boolean;
    _datos alias for $1;
    _inssql varchar := '';
    cursor1 refcursor;

    -- Parametros
    --   1 = Nivel central/Municipios (0/1)
    --   2 = id_institucion
	--   3 = id_procedimiento
    /* Ejemplo de como invocar la función */
	--ejecucion general
    -- select * from cpat.f_pagos(array['','','']);
    --ejecucion nivel central
    -- select * from cpat.f_pagos(array['0','','']);
    -- ejecucion municipal
    -- select * from cpat.f_pagos(array['1','','']);
    -- ejecucion por institucion
    -- select * from cpat.f_pagos(array['','129','']);
    -- ejecucion por procedimiento
    -- select * from cpat.f_pagos(array['','','626']);

    /* 
	CREATE TYPE cpat.t_pagos AS (
		codigo_procedimiento varchar(30),
		nombre_proceso_administrativo text,
		pago_asociado text,
		tipo_moneda text,
		monto text,
		estado_procedimiento text,
		id_procedimiento int4,
		codigo_rnt varchar(30),
		codigo_institucion varchar(30),
		nombre_institucion text,
		region varchar(100),
		validado_autoridad varchar(10),
		tipo_registro text,
		grupo_ltd varchar(50),
		clasificacion_bid varchar(10),
		afecta_ltd varchar(10),
		seguimiento_ltd text
	);
	*/
    
begin
    SET datestyle='ISO, DMY';
    
    _inssql = 'select 
	    ic.id as institucion_id,
	    ic.codigo, 
	    ic.descripcion as institucion,
	    ic.grupo_ltd,
		ic.afecta_ley_21180, 
		ic.seguimiento_ltd, 
		ic.clasificacion_bid,
	    pa.codigo_procedimiento,
	    pa.tipo_procedimiento,
	    pa.nombre_proceso_administrativo, 
	    pa.estado, 
	    r.id_procedimiento, 
	    r.indice, 
	    pa.codigo_rnt, 
	    ic.region,
	    (select r1.id_alternativa from cpat.respuestas r1 where r1.id_pregunta = 15 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) as pago_asociado_id,
	    (select split_part(r1.texto_libre,''||'',1) from cpat.respuestas r1 where r1.id_pregunta = 15 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) as pago_asociado_text,
	    (select split_part(r2.texto_libre,''||'',1) from cpat.respuestas r2 where r2.id_pregunta = 16 and r.id_procedimiento = r2.id_procedimiento and r.indice = r2.indice order by fecha_creacion desc limit 1) as tipo_moneda_text,
	    (select split_part(r3.texto_libre,''||'',1) from cpat.respuestas r3 where r3.id_pregunta = 17 and r.id_procedimiento = r3.id_procedimiento and r.indice = r3.indice order by fecha_creacion desc limit 1) as monto_text
	    from cpat.respuestas r 
	left join cpat.procedimiento_administrativo pa on r.id_procedimiento = pa.id
	left join cpat.instituciones ic on pa.id_institucion = ic.id 
	where pa.activo = true';
   
	if((length(_datos[3]) > 0) and (_datos[3]::integer > 0)) then
        _inssql = _inssql || ' and pa.id = ' || _datos[3]::integer;
    elsif(length(_datos[2]) > 0) then
        _inssql = _inssql || ' and ic.id = ' || _datos[2]::integer;
	elsif(length(_datos[1]) > 0) then             
        if(_datos[1]::integer = 0) then
            _inssql = _inssql || ' and LOWER(ic.tipo) not in (''mun'',''municipalidad'')';
        else
            _inssql = _inssql || ' and LOWER(ic.tipo) in (''mun'',''municipalidad'')';
        end if; 
    end if;

    _inssql = _inssql || ' and r.id_pregunta in (15,16,17) and 
        (select r1.id_alternativa from cpat.respuestas r1 where r1.id_pregunta = 15 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) in (166,61)
        group by
			ic.id,
            ic.codigo, 
            ic.descripcion,
            ic.grupo_ltd,
			ic.afecta_ley_21180, 
			ic.seguimiento_ltd, 
			ic.clasificacion_bid,
            pa.codigo_procedimiento,
            pa.tipo_procedimiento,
            pa.nombre_proceso_administrativo, 
            pa.estado, 
            r.id_procedimiento, 
            r.indice, 
            pa.codigo_rnt, 
            ic.region 
        order by 
            r.id_procedimiento';
    
    open cursor1 for execute _inssql;
    fetch cursor1 into _procedimiento;
    while found loop
        
        varReturn := null;    
        if(_procedimiento.pago_asociado_id in (166,61)) then
                        
            varReturn.codigo_procedimiento := _procedimiento.codigo_procedimiento;
            varReturn.nombre_proceso_administrativo := _procedimiento.nombre_proceso_administrativo;
			varReturn.pago_asociado := _procedimiento.pago_asociado_text;
			varReturn.tipo_moneda := _procedimiento.tipo_moneda_text;
			varReturn.monto := _procedimiento.monto_text;
            varReturn.estado_procedimiento := _procedimiento.estado;
            varReturn.id_procedimiento := _procedimiento.id_procedimiento;
            varReturn.codigo_rnt := _procedimiento.codigo_rnt;
            varReturn.codigo_institucion := _procedimiento.codigo;
            varReturn.nombre_institucion := _procedimiento.institucion;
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

            return next varReturn;
                
        end if;
    
    fetch cursor1 into _procedimiento;
    end loop;
    close cursor1;

exception
    when others then
    _inssql = 'Error grave f_pagos: ' || SQLERRM || ';';
    raise notice '%', _inssql::text;
    
    return next varReturn;
end;
$function$;
        """
    )


def downgrade():
    # restaura la definición original (CREATE OR REPLACE también elimina el SET de la nueva)
    op.execute(
        """
CREATE OR REPLACE FUNCTION cpat.f_pagos(text[])
 RETURNS SETOF cpat.t_pagos
 LANGUAGE plpgsql
AS $function$
declare
    varReturn cpat.t_pagos;
    _procedimiento RECORD;
    _validado_autoridad boolean;
    _datos alias for $1;
    _inssql varchar := '';
    cursor1 refcursor;

    -- Parametros
    --   1 = Nivel central/Municipios (0/1)
    --   2 = id_institucion
	--   3 = id_procedimiento
    /* Ejemplo de como invocar la función */
	--ejecucion general
    -- select * from cpat.f_pagos(array['','','']);
    --ejecucion nivel central
    -- select * from cpat.f_pagos(array['0','','']);
    -- ejecucion municipal
    -- select * from cpat.f_pagos(array['1','','']);
    -- ejecucion por institucion
    -- select * from cpat.f_pagos(array['','129','']);
    -- ejecucion por procedimiento
    -- select * from cpat.f_pagos(array['','','626']);

    /*
	CREATE TYPE cpat.t_pagos AS (
		codigo_procedimiento varchar(30),
		nombre_proceso_administrativo text,
		pago_asociado text,
		tipo_moneda text,
		monto text,
		estado_procedimiento text,
		id_procedimiento int4,
		codigo_rnt varchar(30),
		codigo_institucion varchar(30),
		nombre_institucion text,
		region varchar(100),
		validado_autoridad varchar(10),
		tipo_registro text,
		grupo_ltd varchar(50),
		clasificacion_bid varchar(10),
		afecta_ltd varchar(10),
		seguimiento_ltd text
	);
	*/

begin
    SET datestyle='ISO, DMY';

    _inssql = 'select
	    ic.id as institucion_id,
	    ic.codigo,
	    ic.descripcion as institucion,
	    ic.grupo_ltd,
		ic.afecta_ley_21180,
		ic.seguimiento_ltd,
		ic.clasificacion_bid,
	    pa.codigo_procedimiento,
	    pa.tipo_procedimiento,
	    pa.nombre_proceso_administrativo,
	    pa.estado,
	    r.id_procedimiento,
	    r.indice,
	    pa.codigo_rnt,
	    ic.region,
	    (select r1.id_alternativa from cpat.respuestas r1 where r1.id_pregunta = 15 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) as pago_asociado_id,
	    (select split_part(r1.texto_libre,''||'',1) from cpat.respuestas r1 where r1.id_pregunta = 15 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) as pago_asociado_text,
	    (select split_part(r2.texto_libre,''||'',1) from cpat.respuestas r2 where r2.id_pregunta = 16 and r.id_procedimiento = r2.id_procedimiento and r.indice = r2.indice order by fecha_creacion desc limit 1) as tipo_moneda_text,
	    (select split_part(r3.texto_libre,''||'',1) from cpat.respuestas r3 where r3.id_pregunta = 17 and r.id_procedimiento = r3.id_procedimiento and r.indice = r3.indice order by fecha_creacion desc limit 1) as monto_text
	    from cpat.respuestas r
	left join cpat.procedimiento_administrativo pa on r.id_procedimiento = pa.id
	left join cpat.instituciones ic on pa.id_institucion = ic.id
	where pa.activo = true';

	if((length(_datos[3]) > 0) and (_datos[3]::integer > 0)) then
        _inssql = _inssql || ' and pa.id = ' || _datos[3]::integer;
    elsif(length(_datos[2]) > 0) then
        _inssql = _inssql || ' and ic.id = ' || _datos[2]::integer;
	elsif(length(_datos[1]) > 0) then
        if(_datos[1]::integer = 0) then
            _inssql = _inssql || ' and LOWER(ic.tipo) not in (''mun'',''municipalidad'')';
        else
            _inssql = _inssql || ' and LOWER(ic.tipo) in (''mun'',''municipalidad'')';
        end if;
    end if;

    _inssql = _inssql || ' and r.id_pregunta in (15,16,17) and
        (select r1.id_alternativa from cpat.respuestas r1 where r1.id_pregunta = 15 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) in (166,61)
        group by
			ic.id,
            ic.codigo,
            ic.descripcion,
            ic.grupo_ltd,
			ic.afecta_ley_21180,
			ic.seguimiento_ltd,
			ic.clasificacion_bid,
            pa.codigo_procedimiento,
            pa.tipo_procedimiento,
            pa.nombre_proceso_administrativo,
            pa.estado,
            r.id_procedimiento,
            r.indice,
            pa.codigo_rnt,
            ic.region
        order by
            r.id_procedimiento';

    open cursor1 for execute _inssql;
    fetch cursor1 into _procedimiento;
    while found loop

        varReturn := null;
        if(_procedimiento.pago_asociado_id in (166,61)) then

            varReturn.codigo_procedimiento := _procedimiento.codigo_procedimiento;
            varReturn.nombre_proceso_administrativo := _procedimiento.nombre_proceso_administrativo;
			varReturn.pago_asociado := _procedimiento.pago_asociado_text;
			varReturn.tipo_moneda := _procedimiento.tipo_moneda_text;
			varReturn.monto := _procedimiento.monto_text;
            varReturn.estado_procedimiento := _procedimiento.estado;
            varReturn.id_procedimiento := _procedimiento.id_procedimiento;
            varReturn.codigo_rnt := _procedimiento.codigo_rnt;
            varReturn.codigo_institucion := _procedimiento.codigo;
            varReturn.nombre_institucion := _procedimiento.institucion;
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

            return next varReturn;

        end if;

    fetch cursor1 into _procedimiento;
    end loop;
    close cursor1;

exception
    when others then
    _inssql = 'Error grave f_pagos: ' || SQLERRM || ';';
    raise notice '%', _inssql::text;

    return next varReturn;
end;
$function$;
"""
    )
    op.execute("""DROP FUNCTION public.f_pagos_res(_text);""")
