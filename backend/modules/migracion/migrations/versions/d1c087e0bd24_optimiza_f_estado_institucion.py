"""optimiza f_estado_institucion

Revision ID: d1c087e0bd24
Revises: 20d3d40583f4
Create Date: 2026-11-05 12:42:15.968374

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "d1c087e0bd24"
down_revision = "20d3d40583f4"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE OR REPLACE FUNCTION cpat.f_estado_institucion(id_institucion integer, id_perfil integer)
        RETURNS boolean
        LANGUAGE sql STABLE
        AS $function$
            /* Ejemplo: select cpat.f_estado_institucion(133, 1); */
            -- true si: perfil 1 (administrador)
            --       o institución de nivel central (no municipalidad) que pertenece al indicador de transformación digital
            SELECT coalesce($2 = 1, false)
                OR EXISTS (
                    SELECT 1
                    FROM cpat.instituciones i
                    WHERE i.id = $1
                        AND i.indicador_transformacion_digital IS TRUE
                        AND lower(i.tipo) NOT IN ('mun', 'municipalidad'));
        $function$;
    """)
    op.execute("""
        CREATE OR REPLACE FUNCTION public.f_estado_institucion_res(id_institucion integer, id_perfil integer)
        RETURNS boolean
        LANGUAGE plpgsql
        AS $function$
        declare
            _institucion RECORD;
            _periodo RECORD;
            _estado_periodo RECORD;
            _inssql varchar := '';

            -- Parametros
            --   1 = id_institucion
            --   2 = id_periodo
            /* Ejemplo de como invocar la función */
            -- select * from cpat.f_estado_institucion(133,1);
            
        begin
            SET datestyle='ISO, DMY';

            if (id_perfil = 1) then
                return true;
            end if;
            
            select i.id, i.descripcion, i.indicador_transformacion_digital, i.tipo from cpat.instituciones i where id = id_institucion limit 1 into _institucion;

            -- se valida que no sea municipalidad
            if(LOWER(_institucion.tipo) not in ('mun','municipalidad')) then
                --raise notice 'No es municipio';
                -- se verifica que sea una institucion del indicador
                if(_institucion.indicador_transformacion_digital is true) then
                    --raise notice 'Es del indicador';
                    return true;
                    /*
                    -- Se busca periodo activo o ultimo periodo de actualización cerrado   
                    if((select count(1) from cpat.periodos p where p.fecha_inicio < now() and p.fecha_fin > now()) = 0) then
                        select * from cpat.periodos p where p.fecha_fin < now() order by p.id desc limit 1 into _periodo;
                    else
                        select * from cpat.periodos p where p.fecha_inicio < now() and p.fecha_fin > now() into _periodo;
                    end if;
                    --select * from cpat.periodos p where id = 9 into _periodo; 
            
                    select estado from cpat.periodos_instituciones where periodo_id = _periodo.id and oae_id = _institucion.id into _estado_periodo;
                    -- se verifica el estado de la institucion para el periodo actual
                    if (_estado_periodo.estado in (4,5,7))then
                        return true;
                    end if;
                    */
                end if;
            end if;

            return false;
        exception
            when others then
            _inssql = 'Error grave f_estado_institucion: ' || SQLERRM || ';';
            raise notice '%', _inssql::text;
            
            return false;
        end;
        $function$;
    """)


def downgrade():
    op.execute("""DROP FUNCTION public.f_estado_institucion_res(int4, int4);""")
    op.execute("""
        CREATE OR REPLACE FUNCTION cpat.f_estado_institucion(id_institucion integer, id_perfil integer)
        RETURNS boolean
        LANGUAGE plpgsql
        AS $function$
        declare
            _institucion RECORD;
            _periodo RECORD;
            _estado_periodo RECORD;
            _inssql varchar := '';

            -- Parametros
            --   1 = id_institucion
            --   2 = id_periodo
            /* Ejemplo de como invocar la función */
            -- select * from cpat.f_estado_institucion(133,1);
            
        begin
            SET datestyle='ISO, DMY';

            if (id_perfil = 1) then
                return true;
            end if;
            
            select i.id, i.descripcion, i.indicador_transformacion_digital, i.tipo from cpat.instituciones i where id = id_institucion limit 1 into _institucion;

            -- se valida que no sea municipalidad
            if(LOWER(_institucion.tipo) not in ('mun','municipalidad')) then
                --raise notice 'No es municipio';
                -- se verifica que sea una institucion del indicador
                if(_institucion.indicador_transformacion_digital is true) then
                    --raise notice 'Es del indicador';
                    return true;
                    /*
                    -- Se busca periodo activo o ultimo periodo de actualización cerrado   
                    if((select count(1) from cpat.periodos p where p.fecha_inicio < now() and p.fecha_fin > now()) = 0) then
                        select * from cpat.periodos p where p.fecha_fin < now() order by p.id desc limit 1 into _periodo;
                    else
                        select * from cpat.periodos p where p.fecha_inicio < now() and p.fecha_fin > now() into _periodo;
                    end if;
                    --select * from cpat.periodos p where id = 9 into _periodo; 
            
                    select estado from cpat.periodos_instituciones where periodo_id = _periodo.id and oae_id = _institucion.id into _estado_periodo;
                    -- se verifica el estado de la institucion para el periodo actual
                    if (_estado_periodo.estado in (4,5,7))then
                        return true;
                    end if;
                    */
                end if;
            end if;

            return false;
        exception
            when others then
            _inssql = 'Error grave f_estado_institucion: ' || SQLERRM || ';';
            raise notice '%', _inssql::text;
            
            return false;
        end;
        $function$;
    """)
