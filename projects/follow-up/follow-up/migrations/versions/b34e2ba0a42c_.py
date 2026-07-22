"""empty message

Revision ID: b34e2ba0a42c
Revises: 9d5117a417c3
Create Date: 2026-04-14 11:03:24.980410

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b34e2ba0a42c'
down_revision = '9d5117a417c3'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE OR REPLACE FUNCTION plan.f_general_plan_progress(_oae_id character varying DEFAULT NULL::character varying)
         RETURNS json
         LANGUAGE plpgsql
        AS $function$
                DECLARE
                    -- SQL Dinámico
                    _inssql varchar := '';
                    _milsql varchar := '';
                    _actsql varchar := '';
                    _result JSON;
                    
                    -- Contadores de Iniciativas
                    _total_initiatives integer := 0;
                    _with_start_ini integer := 0;
                    _with_progress_ini integer := 0;
                    _without_start_ini integer := 0;

                    -- Contadores de Hitos
                    _total_milestones integer := 0;
                    _total_postponed integer := 0;
                    _with_startmil integer := 0; -- Este cuenta hitos completados dentro de la iniciativa actual
                    
                    -- Hitos por estado (Solo si los vas a retornar luego)
                    _with_start_mil integer := 0;
                    _with_progress_mil integer := 0;
                    _without_start_mil integer := 0;
                   
                    -- Contadores de Actividades
                    _total_activities integer := 0;
                    _with_start integer := 0;

                    -- Records para los loops
                    _initiative RECORD;
                    _milestone RECORD;
                    _activity RECORD;

                    -- refcursor para recorridos
                    cursor1 refcursor;
                    cursor2 refcursor;
                    cursor3 refcursor;

                    _v_year varchar := '';
                    /*
                    select * from plan.general_plan_progress('78df4e68-8d78-4608-8183-a9a7c58eefd8');
                    select * from plan.general_plan_progress('9a60f7ed-fa09-406e-88a5-a58c7eada891');
                    select * from plan.general_plan_progress();
                    */
                BEGIN
                    SET datestyle='ISO, DMY';
                    _v_year := EXTRACT(YEAR FROM now())::varchar;

                    IF(LENGTH(_oae_id) > 4)THEN
                        _inssql := 'select * from plan.initiatives_oaes where oae_id = '''|| _oae_id || ''' and ';
                    ELSE
                        _inssql := 'select * from plan.initiatives_oaes where ';
                    END IF;

                    _inssql = _inssql || 'id in (
                        select initiative_oae_id from plan.activities_milestones 
                        where type_id = 2 and EXTRACT(YEAR FROM end_date) = EXTRACT(YEAR FROM now())
                    )';

                    open cursor1 for execute _inssql;
                    fetch cursor1 into _initiative;
                        while found loop
                            -- total de iniciativas
                            _total_initiatives = (_total_initiatives + 1);
                            _milsql := 'select * from plan.activities_milestones where type_id = 2 and EXTRACT(YEAR FROM end_date) = EXTRACT(YEAR FROM now()) and initiative_oae_id = ''' || _initiative.id ||''''; 

                            _with_startmil := 0;

                            open cursor2 for execute _milsql;
                            fetch cursor2 into _milestone;
                                while found loop
                                    -- total de hitos
                                    _total_milestones = (_total_milestones + 1);
                                    _actsql := 'select * from plan.activities_milestones where type_id = 1 and parent_id = ''' || _milestone."label" || ''' and initiative_oae_id = ''' || _initiative.id || ''''; 
                                    
                                    -- hitos postergados
                                    IF(_milestone.postponed = true)THEN
                                        _total_postponed = (_total_postponed + 1);
                                    END IF;
                                    IF(_milestone.completed = true)THEN
                                        _with_startmil = (_with_startmil + 1);                
                                    END IF;

                                    _with_start := 0;
                                    _total_activities := 0;

                                    open cursor3 for execute _actsql;
                                    fetch cursor3 into _activity;
                                        while found loop
                                            --Finalizada    1                
                                            --Sin finalizar    2
                                            _total_activities = (_total_activities + 1);
                                            --if(_activity.completed = true)THEN
                                                --_with_start = (_with_start + 1);                
                                            --END IF;
                                            if (_activity.response->>'selected_status') = '1' THEN
                                                _with_start = (_with_start + 1);                
                                            END IF;
                                        fetch cursor3 into _activity;
                                    end loop;
                                    close cursor3;
                                    
                                    IF _total_activities > 0 THEN
                                        IF _total_activities = _with_start THEN
                                            -- hitos cumplidos
                                            _with_start_mil := _with_start_mil + 1;

                                        ELSIF _with_start = 0 THEN
                                            -- Hitos en sin iniciar
                                            _without_start_mil := _without_start_mil + 1;
                                            
                                        ELSIF _with_start > 0 AND _total_activities > _with_start THEN
                                            -- Hitos en progreso
                                            _with_progress_mil := _with_progress_mil + 1;

                                        END IF;
                                    END IF;
                                    
                                fetch cursor2 into _milestone;
                            end loop;
                            close cursor2;

                            IF _total_milestones > 0 THEN
                                IF _total_milestones = _with_startmil THEN
                                    -- hitos cumplidos
                                    _with_start_ini := _with_start_ini + 1;

                                ELSIF _with_startmil = 0 THEN
                                    -- Hitos en sin iniciar
                                    _without_start_ini := _without_start_ini + 1;
                                    
                                ELSIF _with_startmil > 0 AND _total_milestones > _with_startmil THEN
                                    -- Hitos en progreso
                                    _with_progress_ini := _with_progress_ini + 1;

                                END IF;
                            END IF;


                        fetch cursor1 into _initiative;
                    end loop;
                    close cursor1;

                    /*
                    RAISE NOTICE 'Hitos totales: %', _total_milestones;
                    RAISE NOTICE 'Hitos pospuestos: %', _total_postponed;
                    RAISE NOTICE 'Hitos cumplidos: %', _with_start_mil;
                    RAISE NOTICE 'Hitos en progreso: %', _with_progress_mil;
                    RAISE NOTICE 'Hitos sin iniciar: %', _without_start_mil;
                    RAISE NOTICE 'Iniciativas totales: %', _total_initiatives;
                    RAISE NOTICE 'Iniciativas cumplidas: %', _with_start_ini;
                    RAISE NOTICE 'Iniciativas en progreso: %', _with_progress_ini;
                    RAISE NOTICE 'Iniciativas sin iniciar: %', _without_start_ini;
                    */

                    select row_to_json(tb) as data from 
                    (select 
                         _v_year as year, 
                        _total_milestones as total_milestones,
                        _total_postponed as total_postponed,
                        _with_start_mil as with_start_mil,
                        CONCAT(ROUND((_with_start_mil * 100)/_total_milestones),'%') as pct_with_start_mil,
                        _with_progress_mil as with_progress_mil,
                        CONCAT(ROUND((_with_progress_mil * 100)/_total_milestones),'%') as pct_with_progress_mil,
                        _without_start_mil as without_start_mil,
                        CONCAT(ROUND((_without_start_mil * 100)/_total_milestones),'%') as pct_without_start_mil,
                        _total_initiatives as total_initiatives,
                        _with_start_ini as with_start_ini,
                        CONCAT(ROUND((_with_start_ini * 100)/_total_initiatives),'%') as pct_with_start_ini,
                        _with_progress_ini as with_progress_ini,
                        CONCAT(ROUND((_with_progress_ini * 100)/_total_initiatives),'%') as pct_with_progress_ini,
                        _without_start_ini as without_start_ini,
                        CONCAT(ROUND((_without_start_ini * 100)/_total_initiatives),'%') as pct_without_start_ini
                    ) tb into _result;
                    RETURN _result;
                EXCEPTION
                    WHEN OTHERS THEN
                        _inssql := 'Error grave f_general_plan_progress: ' || SQLERRM || ';';
                        RAISE NOTICE '%', _inssql::text;
                        RETURN '{"code": 500, "error": "Internal Server Error" }'::json;
                END;
                $function$;
""")


def downgrade():
    op.execute(""" DROP FUNCTION plan.f_general_plan_progress(varchar); """)
