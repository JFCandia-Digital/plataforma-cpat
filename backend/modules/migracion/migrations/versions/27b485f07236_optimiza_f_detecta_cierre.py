"""optimiza f_detecta_cierre

Revision ID: 27b485f07236
Revises: a3c7e91f5b2d
Create Date: 2026-11-05 11:10:40.044254

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "27b485f07236"
down_revision = "a3c7e91f5b2d"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""DROP FUNCTION cpat.f_detecta_cierre(int4, int4);""")
    op.execute("""
        CREATE OR REPLACE FUNCTION cpat.f_detecta_cierre(id_institucion integer, id_perfil integer)
        RETURNS boolean
        LANGUAGE sql STABLE
        AS $function$
            /* Estados a validar según perfil */
            -- 2 Coordinador de transformación digital => estado 5 (Enviado por el CTD) en el período vigente
            -- 3 Autoridad institucional               => estado 4 (Aprobado por la autoridad) en cualquier período
            -- Ejemplo: select cpat.f_detecta_cierre(133,3);
            SELECT CASE $2
                WHEN 3 THEN EXISTS (
                    SELECT 1
                    FROM cpat.periodos_instituciones pi
                    WHERE pi.oae_id = $1
                    AND pi.estado = 4)
                WHEN 2 THEN EXISTS (
                    SELECT 1
                    FROM cpat.periodos_instituciones pi
                    WHERE pi.oae_id = $1
                    AND pi.estado = 5
                    AND pi.periodo_id = coalesce(
                            -- período vigente
                            (SELECT p.id FROM cpat.periodos p
                            WHERE p.fecha_inicio < now() AND p.fecha_fin > now()
                            ORDER BY p.id DESC LIMIT 1),
                            -- si no hay vigente: último período cerrado
                            (SELECT p.id FROM cpat.periodos p
                            WHERE p.fecha_fin < now()
                            ORDER BY p.id DESC LIMIT 1)
                        ))
                ELSE false
            END;
        $function$;
    """)
    op.execute("""
        CREATE OR REPLACE FUNCTION public.f_detecta_cierre_res(id_institucion integer, id_perfil integer)
        RETURNS boolean
        LANGUAGE plpgsql
        AS $function$
                declare
                    cursor1 refcursor;
                    _result Bool := false;
                    _periodo RECORD;
                    _periodo_actual RECORD;
                    _estados_periodos RECORD;
                    _inssql varchar := '';
                    -- Parametros
                    --   1 = id_institucion
                    --   2 = id_periodo
                    /* Estados a validar según perfil */
                    -- 2 Coordinador de transformacion digital 	=> (5 Enviado por el CTD)
                    -- 3 Autoridad Institucional 				=> (4 Aprobado por la autoridad)
                    /* Ejemplo de como invocar la función */
                    -- select * from cpat.f_detecta_cierre(133,3);
                begin
                    SET datestyle='ISO, DMY';
                    _inssql = 'select * from cpat.periodos_instituciones pi where oae_id = ' || id_institucion;

                    open cursor1 for execute _inssql;
                    fetch cursor1 into _estados_periodos;
                    while found loop

                        if(id_perfil = 3 and _estados_periodos.estado = 4) then
                        -- caso Autoridad
                            _result := true;
                        end if;

                        if(id_perfil = 2) then
                        -- caso CTD	
                            --se busca el ultimo periodo vigente o actual
                            if((select count(1) from cpat.periodos p where p.fecha_inicio < now() and p.fecha_fin > now()) = 0) then
                                select * from cpat.periodos p where p.fecha_fin < now() order by p.id desc limit 1 into _periodo;
                            else
                                select * from cpat.periodos p where p.fecha_inicio < now() and p.fecha_fin > now() into _periodo;
                            end if;

                            select * from cpat.periodos_instituciones pi where pi.oae_id = id_institucion and pi.periodo_id = _periodo.id into _periodo_actual;
                            if(_periodo_actual.estado = 5) then
                                _result := true;
                            end if;
                        end if;
                    fetch cursor1 into _estados_periodos;
                    end loop;
                    close cursor1;

                    return _result;
            exception
                when others then
                _inssql = 'Error grave f_detecta_cierre: ' || SQLERRM || ';';
                raise notice '%', _inssql::text;
                
                return false;
            end;
            $function$;
    """)


def downgrade():
    op.execute("""DROP FUNCTION cpat.f_detecta_cierre(int4, int4);""")
    op.execute("""DROP FUNCTION public.f_detecta_cierre_res(int4, int4);""")
    op.execute("""
        CREATE OR REPLACE FUNCTION cpat.f_detecta_cierre(id_institucion integer, id_perfil integer)
        RETURNS boolean
        LANGUAGE plpgsql
        AS $function$
                declare
                    cursor1 refcursor;
                    _result Bool := false;
                    _periodo RECORD;
                    _periodo_actual RECORD;
                    _estados_periodos RECORD;
                    _inssql varchar := '';
                    -- Parametros
                    --   1 = id_institucion
                    --   2 = id_periodo
                    /* Estados a validar según perfil */
                    -- 2 Coordinador de transformacion digital 	=> (5 Enviado por el CTD)
                    -- 3 Autoridad Institucional 				=> (4 Aprobado por la autoridad)
                    /* Ejemplo de como invocar la función */
                    -- select * from cpat.f_detecta_cierre(133,3);
                begin
                    SET datestyle='ISO, DMY';
                    _inssql = 'select * from cpat.periodos_instituciones pi where oae_id = ' || id_institucion;

                    open cursor1 for execute _inssql;
                    fetch cursor1 into _estados_periodos;
                    while found loop

                        if(id_perfil = 3 and _estados_periodos.estado = 4) then
                        -- caso Autoridad
                            _result := true;
                        end if;

                        if(id_perfil = 2) then
                        -- caso CTD	
                            --se busca el ultimo periodo vigente o actual
                            if((select count(1) from cpat.periodos p where p.fecha_inicio < now() and p.fecha_fin > now()) = 0) then
                                select * from cpat.periodos p where p.fecha_fin < now() order by p.id desc limit 1 into _periodo;
                            else
                                select * from cpat.periodos p where p.fecha_inicio < now() and p.fecha_fin > now() into _periodo;
                            end if;

                            select * from cpat.periodos_instituciones pi where pi.oae_id = id_institucion and pi.periodo_id = _periodo.id into _periodo_actual;
                            if(_periodo_actual.estado = 5) then
                                _result := true;
                            end if;
                        end if;
                    fetch cursor1 into _estados_periodos;
                    end loop;
                    close cursor1;

                    return _result;
            exception
                when others then
                _inssql = 'Error grave f_detecta_cierre: ' || SQLERRM || ';';
                raise notice '%', _inssql::text;
                
                return false;
            end;
            $function$;
    """)
