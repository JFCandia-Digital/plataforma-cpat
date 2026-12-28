"""optimiza f_marco_normativo

Reemplaza cpat.f_marco_normativo por una versión basada en conjuntos: sin cursor, sin SQL armado
por concatenación, sin subconsultas correlacionadas por respuesta ni llamadas a f_detecta_cierre.
Misma firma, mismas filas y mismo orden.

Revision ID: 2598237f87bc
Revises: 277859a120fe
Create Date: 2026-11-05 16:52:35.685345

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "2598237f87bc"
down_revision = "277859a120fe"
branch_labels = None
depends_on = None


def _asegurar_tipo() -> None:
    # El tipo venía del volcado. Alembic no lo creaba: una base vacía lo necesita
    # antes de CREATE FUNCTION ... RETURNS SETOF cpat.t_marco_normativo.
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1
                FROM pg_type t
                JOIN pg_namespace n ON n.oid = t.typnamespace
                WHERE n.nspname = 'cpat' AND t.typname = 't_marco_normativo'
            ) THEN
                CREATE TYPE cpat.t_marco_normativo AS (
                    codigo_procedimiento varchar(30),
                    nombre_proceso_administrativo text,
                    otra_fuente varchar(30),
                    tipo_fuente text,
                    nombre_fuente text,
                    url_fuente text,
                    estado_procedimiento text,
                    id_procedimiento int4,
                    codigo_rnt varchar(30),
                    codigo_institucion varchar(30),
                    nombre_institucion text,
                    region varchar(100),
                    validado_autoridad varchar(10),
                    tipo_registro text,
                    grupo_ltd varchar(50),
                    tipo_institucion varchar(50),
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
CREATE OR REPLACE FUNCTION cpat.f_marco_normativo(text[])
 RETURNS SETOF cpat.t_marco_normativo
 LANGUAGE plpgsql
 STABLE
 SET plan_cache_mode = force_custom_plan   -- plan por llamada: los filtros cambian mucho el volumen
AS $function$
/*
    Otras fuentes normativas de procedimientos activos: una fila por cada fuente (índice) declarada.
    Solo procedimientos cuya última respuesta a la pregunta 11 es 52 (tiene otras fuentes).

    Parámetros (text[]):
      [1] Nivel: '0' = nivel central, '1' = municipios
      [2] id_institucion
      [3] id_procedimiento (si viene informado, [1] y [2] se ignoran; '0' = sin filtro)

    Ejemplos:
      select * from cpat.f_marco_normativo(array['','','']);      -- general
      select * from cpat.f_marco_normativo(array['0','','']);     -- nivel central
      select * from cpat.f_marco_normativo(array['1','','']);     -- municipal
      select * from cpat.f_marco_normativo(array['','129','']);   -- por institución
      select * from cpat.f_marco_normativo(array['','','653']);   -- por procedimiento
*/
DECLARE
    _datos   ALIAS FOR $1;
    _id_proc int;
    _id_inst int;
    _nivel   int;
    _insts   int[];   -- instituciones del nivel pedido (central o municipal)
BEGIN
    -- misma precedencia que la versión original
    IF length(_datos[3]) > 0 THEN
        IF _datos[3]::int > 0 THEN
            _id_proc := _datos[3]::int;
        END IF;
    ELSIF length(_datos[2]) > 0 THEN
        _id_inst := _datos[2]::int;
    ELSIF length(_datos[1]) > 0 THEN
        _nivel := _datos[1]::int;
        -- se resuelve antes como lista de ids: el planificador estima muy mal lower(tipo) IN (...)
        -- dentro de la consulta (calcula ~700 procedimientos municipales en vez de ~40.000)
        _insts := ARRAY(SELECT ii.id
                          FROM cpat.instituciones ii
                         WHERE CASE WHEN _nivel = 0 THEN lower(ii.tipo) NOT IN ('mun','municipalidad')
                                    ELSE lower(ii.tipo) IN ('mun','municipalidad') END);
    END IF;

    RETURN QUERY
    WITH base AS (
        SELECT pa.id, pa.codigo_procedimiento, pa.tipo_procedimiento, pa.nombre_proceso_administrativo,
               pa.estado, pa.codigo_rnt,
               ic.id AS institucion_id, ic.codigo, ic.descripcion AS institucion, ic.grupo_ltd,
               ic.afecta_ley_21180, ic.seguimiento_ltd, ic.clasificacion_bid, ic.tipo, ic.region
          FROM cpat.procedimiento_administrativo pa
          LEFT JOIN cpat.instituciones ic ON ic.id = pa.id_institucion
         WHERE pa.activo = true
           AND (_id_proc IS NULL OR pa.id = _id_proc)
           AND (_id_inst IS NULL OR ic.id = _id_inst)
           AND (_insts IS NULL OR pa.id_institucion = ANY (_insts))
    ),
    -- última respuesta a la pregunta 11 (otras fuentes normativas)
    p11 AS (
        SELECT DISTINCT ON (r.id_procedimiento)
               r.id_procedimiento, r.id_alternativa, split_part(r.texto_libre, '||', 1) AS texto
          FROM cpat.respuestas r
         WHERE r.id_pregunta = 11 AND r.id_procedimiento IN (SELECT id FROM base)
         ORDER BY r.id_procedimiento, r.fecha_creacion DESC, r.id DESC
    ),
    con_fuentes AS (
        SELECT * FROM p11 WHERE id_alternativa = 52
    ),
    -- una fila por cada índice presente en las preguntas 11, 12, 13 o 65, con la última
    -- respuesta de ese índice para el tipo (12), el nombre (13) y la URL (65) de la fuente
    fuentes AS (
        SELECT r.id_procedimiento, r.indice,
               (array_agg(split_part(r.texto_libre, '||', 1) ORDER BY r.fecha_creacion DESC, r.id DESC)
                    FILTER (WHERE r.id_pregunta = 12))[1] AS tipo_fuente,
               (array_agg(split_part(r.texto_libre, '||', 1) ORDER BY r.fecha_creacion DESC, r.id DESC)
                    FILTER (WHERE r.id_pregunta = 13))[1] AS nombre_fuente,
               (array_agg(split_part(r.texto_libre, '||', 1) ORDER BY r.fecha_creacion DESC, r.id DESC)
                    FILTER (WHERE r.id_pregunta = 65))[1] AS url_fuente
          FROM cpat.respuestas r
         WHERE r.id_pregunta IN (11, 12, 13, 65)
           AND r.id_procedimiento IN (SELECT id_procedimiento FROM con_fuentes)
         GROUP BY r.id_procedimiento, r.indice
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
        cf.texto::varchar(30)                                            AS otra_fuente,
        f.tipo_fuente::text                                              AS tipo_fuente,
        f.nombre_fuente::text                                            AS nombre_fuente,
        f.url_fuente::text                                               AS url_fuente,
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
        (CASE WHEN lower(b.tipo) IN ('mun','municipalidad') THEN 'Municipalidad' ELSE 'Nivel central' END)::varchar(50) AS tipo_institucion,
        (CASE WHEN b.clasificacion_bid IS TRUE THEN 'Sí' END)::varchar(10) AS clasificacion_bid,
        (CASE b.afecta_ley_21180 WHEN '0' THEN 'No' WHEN '1' THEN 'Sí' END)::varchar(10) AS afecta_ltd,
        (CASE b.seguimiento_ltd
            WHEN '0' THEN 'No'
            WHEN '1' THEN 'Sí'
            WHEN '2' THEN 'Sí, Seguimiento Corfo'
            WHEN '3' THEN 'Sí, Seguimiento Hospitales'
            WHEN '4' THEN 'Sí, Voluntario' END)::text                   AS seguimiento_ltd
      FROM fuentes f
      JOIN con_fuentes cf    ON cf.id_procedimiento = f.id_procedimiento
      JOIN base b            ON b.id = f.id_procedimiento
      LEFT JOIN autoridad au ON au.oae_id = b.institucion_id
     ORDER BY b.id, f.indice;
END;
$function$;
"""
    )
    op.execute("""
CREATE OR REPLACE FUNCTION public.f_marco_normativo_res(text[])
 RETURNS SETOF cpat.t_marco_normativo
 LANGUAGE plpgsql
AS $function$
declare
    varReturn cpat.t_marco_normativo;
    _procedimiento RECORD;
    _validado_autoridad boolean;
    _datos alias for $1;
    _inssql varchar := '';
    cursor1 refcursor;

    -- Parametros
    --   1 = Nivel central/Municipios (0/1)
    --   2 = id_institucion
    /* Ejemplo de como invocar la función */
	--ejecucion general
    -- select * from cpat.f_marco_normativo(array['','','']);
    --ejecucion nivel central
    -- select * from cpat.f_marco_normativo(array['0','','']);
    -- ejecucion municipal
    -- select * from cpat.f_marco_normativo(array['1','','']);
    -- ejecucion por institucion
    -- select * from cpat.f_marco_normativo(array['','129','']);
    -- ejecucion por procedimiento
    -- select * from cpat.f_marco_normativo(array['','','653']);


    --DROP TYPE cpat.t_marco_normativo;
    /*
    CREATE TYPE cpat.t_marco_normativo AS (
		codigo_procedimiento varchar(30),
		nombre_proceso_administrativo text,
		otra_fuente varchar(30),
		tipo_fuente text,
		nombre_fuente text,
		url_fuente text,
		estado_procedimiento text,
		id_procedimiento int4,
		codigo_rnt varchar(30),
		codigo_institucion varchar(30),
		nombre_institucion text,
		region varchar(100),
		validado_autoridad varchar(10),
		tipo_registro text,
		grupo_ltd varchar(50),
		tipo_institucion varchar(50),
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
			ic.tipo,
            pa.codigo_procedimiento,
            pa.tipo_procedimiento,
            pa.nombre_proceso_administrativo,
            pa.estado,
            r.id_procedimiento,
            r.indice,
            pa.codigo_rnt,
            ic.region,
            (select r1.id_alternativa from cpat.respuestas r1 where r1.id_pregunta = 11 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) as otra_fuente_id,
            (select split_part(r1.texto_libre,''||'',1) from cpat.respuestas r1 where r1.id_pregunta = 11 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) as otra_fuente_text,
            (select split_part(r2.texto_libre,''||'',1) from cpat.respuestas r2 where r2.id_pregunta = 12 and r.id_procedimiento = r2.id_procedimiento and r.indice = r2.indice order by fecha_creacion desc limit 1) as tipo_fuente_text,
            (select split_part(r3.texto_libre,''||'',1) from cpat.respuestas r3 where r3.id_pregunta = 13 and r.id_procedimiento = r3.id_procedimiento and r.indice = r3.indice order by fecha_creacion desc limit 1) as nombre_fuente_text,
            (select split_part(r4.texto_libre,''||'',1) from cpat.respuestas r4 where r4.id_pregunta = 65 and r.id_procedimiento = r4.id_procedimiento and r.indice = r4.indice order by fecha_creacion desc limit 1) as url_fuente_text
            from cpat.respuestas r
        left join cpat.procedimiento_administrativo pa on r.id_procedimiento = pa.id
        left join cpat.instituciones ic on pa.id_institucion = ic.id
        where pa.activo = true';

    if(length(_datos[3]) > 0) then
        if(_datos[3]::integer > 0) then
            _inssql = _inssql || ' and pa.id = ' || _datos[3]::integer;
        end if;
	elsif(length(_datos[2]) > 0) then
        --raise notice 'Reporte de institucion';
        _inssql = _inssql || ' and ic.id = ' || _datos[2]::integer;
    elsif(length(_datos[1]) > 0) then
        if(_datos[1]::integer = 0) then
            --raise notice 'Reporte de Nivel Central';
            _inssql = _inssql || ' and LOWER(ic.tipo) not in (''mun'',''municipalidad'')';
        else
            --raise notice 'Reporte de Municipios';
            _inssql = _inssql || ' and LOWER(ic.tipo) in (''mun'',''municipalidad'')';
        end if;
    end if;

    _inssql = _inssql || ' and r.id_pregunta in (11,12,13,65) and
        (select r1.id_alternativa from cpat.respuestas r1 where r1.id_pregunta = 11 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) = 52
        group by
            ic.id,
            ic.codigo,
            ic.descripcion,
            ic.grupo_ltd,
			ic.afecta_ley_21180,
			ic.seguimiento_ltd,
			ic.clasificacion_bid,
			ic.tipo,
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
        --raise notice 'id_alternativa: %',_procedimiento.otra_fuente_id;
        if(_procedimiento.otra_fuente_id = 52) then

            varReturn.codigo_procedimiento := _procedimiento.codigo_procedimiento;
            varReturn.nombre_proceso_administrativo := _procedimiento.nombre_proceso_administrativo;
            varReturn.otra_fuente := _procedimiento.otra_fuente_text;
            varReturn.tipo_fuente := _procedimiento.tipo_fuente_text;
            varReturn.nombre_fuente := _procedimiento.nombre_fuente_text;
            varReturn.url_fuente := _procedimiento.url_fuente_text;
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
    op.execute("""
CREATE OR REPLACE FUNCTION cpat.f_marco_normativo(text[])
 RETURNS SETOF cpat.t_marco_normativo
 LANGUAGE plpgsql
AS $function$
declare
    varReturn cpat.t_marco_normativo;
    _procedimiento RECORD;
    _validado_autoridad boolean;
    _datos alias for $1;
    _inssql varchar := '';
    cursor1 refcursor;

    -- Parametros
    --   1 = Nivel central/Municipios (0/1)
    --   2 = id_institucion
    /* Ejemplo de como invocar la función */
	--ejecucion general
    -- select * from cpat.f_marco_normativo(array['','','']);
    --ejecucion nivel central
    -- select * from cpat.f_marco_normativo(array['0','','']);
    -- ejecucion municipal
    -- select * from cpat.f_marco_normativo(array['1','','']);
    -- ejecucion por institucion
    -- select * from cpat.f_marco_normativo(array['','129','']);
    -- ejecucion por procedimiento
    -- select * from cpat.f_marco_normativo(array['','','653']);


    --DROP TYPE cpat.t_marco_normativo;
    /*
    CREATE TYPE cpat.t_marco_normativo AS (
		codigo_procedimiento varchar(30),
		nombre_proceso_administrativo text,
		otra_fuente varchar(30),
		tipo_fuente text,
		nombre_fuente text,
		url_fuente text,
		estado_procedimiento text,
		id_procedimiento int4,
		codigo_rnt varchar(30),
		codigo_institucion varchar(30),
		nombre_institucion text,
		region varchar(100),
		validado_autoridad varchar(10),
		tipo_registro text,
		grupo_ltd varchar(50),
		tipo_institucion varchar(50),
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
			ic.tipo,
            pa.codigo_procedimiento,
            pa.tipo_procedimiento,
            pa.nombre_proceso_administrativo,
            pa.estado,
            r.id_procedimiento,
            r.indice,
            pa.codigo_rnt,
            ic.region,
            (select r1.id_alternativa from cpat.respuestas r1 where r1.id_pregunta = 11 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) as otra_fuente_id,
            (select split_part(r1.texto_libre,''||'',1) from cpat.respuestas r1 where r1.id_pregunta = 11 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) as otra_fuente_text,
            (select split_part(r2.texto_libre,''||'',1) from cpat.respuestas r2 where r2.id_pregunta = 12 and r.id_procedimiento = r2.id_procedimiento and r.indice = r2.indice order by fecha_creacion desc limit 1) as tipo_fuente_text,
            (select split_part(r3.texto_libre,''||'',1) from cpat.respuestas r3 where r3.id_pregunta = 13 and r.id_procedimiento = r3.id_procedimiento and r.indice = r3.indice order by fecha_creacion desc limit 1) as nombre_fuente_text,
            (select split_part(r4.texto_libre,''||'',1) from cpat.respuestas r4 where r4.id_pregunta = 65 and r.id_procedimiento = r4.id_procedimiento and r.indice = r4.indice order by fecha_creacion desc limit 1) as url_fuente_text
            from cpat.respuestas r
        left join cpat.procedimiento_administrativo pa on r.id_procedimiento = pa.id
        left join cpat.instituciones ic on pa.id_institucion = ic.id
        where pa.activo = true';

    if(length(_datos[3]) > 0) then
        if(_datos[3]::integer > 0) then
            _inssql = _inssql || ' and pa.id = ' || _datos[3]::integer;
        end if;
	elsif(length(_datos[2]) > 0) then
        --raise notice 'Reporte de institucion';
        _inssql = _inssql || ' and ic.id = ' || _datos[2]::integer;
    elsif(length(_datos[1]) > 0) then
        if(_datos[1]::integer = 0) then
            --raise notice 'Reporte de Nivel Central';
            _inssql = _inssql || ' and LOWER(ic.tipo) not in (''mun'',''municipalidad'')';
        else
            --raise notice 'Reporte de Municipios';
            _inssql = _inssql || ' and LOWER(ic.tipo) in (''mun'',''municipalidad'')';
        end if;
    end if;

    _inssql = _inssql || ' and r.id_pregunta in (11,12,13,65) and
        (select r1.id_alternativa from cpat.respuestas r1 where r1.id_pregunta = 11 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) = 52
        group by
            ic.id,
            ic.codigo,
            ic.descripcion,
            ic.grupo_ltd,
			ic.afecta_ley_21180,
			ic.seguimiento_ltd,
			ic.clasificacion_bid,
			ic.tipo,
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
        --raise notice 'id_alternativa: %',_procedimiento.otra_fuente_id;
        if(_procedimiento.otra_fuente_id = 52) then

            varReturn.codigo_procedimiento := _procedimiento.codigo_procedimiento;
            varReturn.nombre_proceso_administrativo := _procedimiento.nombre_proceso_administrativo;
            varReturn.otra_fuente := _procedimiento.otra_fuente_text;
            varReturn.tipo_fuente := _procedimiento.tipo_fuente_text;
            varReturn.nombre_fuente := _procedimiento.nombre_fuente_text;
            varReturn.url_fuente := _procedimiento.url_fuente_text;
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
    op.execute("""DROP FUNCTION public.f_marco_normativo_res(_text);""")
