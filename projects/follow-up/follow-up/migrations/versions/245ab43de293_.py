"""empty message

Revision ID: 245ab43de293
Revises: d649151571c8
Create Date: 2026-07-21 16:38:53.675684

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '245ab43de293'
down_revision = 'd649151571c8'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" DROP FUNCTION IF EXISTS plan.f_general_plan_progress(varchar); """)

    op.execute(""" 
        CREATE OR REPLACE FUNCTION plan.f_general_plan_progress( _anio integer, _oae_id character varying DEFAULT NULL::character varying)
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
            _ini_completed integer := 0;
            _ini_in_progress integer := 0;
            _ini_without_progress integer := 0;

            -- Contadores de Hitos
            _total_milestones integer := 0;
            _total_postponed integer := 0;
            _with_startmil integer := 0; -- Este cuenta hitos completados dentro de la iniciativa actual
            

            -- Hitos por estado (Solo si los vas a retornar luego)
            _mil_completed integer := 0;
            _mil_in_progress integer := 0;
            _mil_without_progress integer := 0;
           
            -- Contadores de Actividades
            _with_start integer := 0;

            -- Records para los loops
            _initiative RECORD;
            _milestone RECORD;
            _activity RECORD;

            -- refcursor para recorridos
            cursor1 refcursor;
            cursor2 refcursor;
            cursor3 refcursor;

            /*
            select * from plan.f_general_plan_progress(2026,'78df4e68-8d78-4608-8183-a9a7c58eefd8');
            select * from plan.f_general_plan_progress(2026,'9a60f7ed-fa09-406e-88a5-a58c7eada891');
            select * from plan.f_general_plan_progress(2026);
            PE-SUB-00575    Subsecretaría del Interior
            select * from plan.f_general_plan_progress(2026,'1d1b9b31-60c6-48c8-b8ff-6fe48c9e5297');
            */
        BEGIN
            SET datestyle='ISO, DMY';

            IF(LENGTH(_oae_id) > 4)THEN
                _inssql := 'select * from plan.initiatives_oaes where oae_id = '''|| _oae_id ||''' and ';
            ELSE
                _inssql := 'select * from plan.initiatives_oaes where ';
            END IF;

            _inssql = _inssql || 'id in (
                select initiative_oae_id from plan.activities_milestones 
                where type_id = 2 and EXTRACT(YEAR FROM end_date) = '|| _anio ||'
            )';

             -- RAISE NOTICE '_inssql: %', _inssql;

            open cursor1 for execute _inssql;
            fetch cursor1 into _initiative;
                while found loop

                    _with_startmil := 0;
                    _milsql := 'select * from plan.activities_milestones where type_id = 2 and EXTRACT(YEAR FROM end_date) = EXTRACT(YEAR FROM now()) and initiative_oae_id = ''' || _initiative.id ||''''; 

                    open cursor2 for execute _milsql;
                    fetch cursor2 into _milestone;
                        while found loop

                            _with_start := 0;
                            _actsql := 'select * from plan.activities_milestones where type_id = 1 and parent_id = ''' || _milestone."label" || ''' and initiative_oae_id = ''' || _initiative.id || ''''; 

                            open cursor3 for execute _actsql;
                            fetch cursor3 into _activity;
                                while found loop
                                    -- Finalizada    1                
                                    -- Sin finalizar    2
                                    -- actividades completadas
                                    if (_activity.response->>'selected_status') = '1' THEN
                                        _with_start = (_with_start + 1);                
                                    END IF;
                                fetch cursor3 into _activity;
                            end loop;
                            close cursor3;

                            -- total de hitos
                            _total_milestones = (_total_milestones + 1);

                            -- hitos postergados
                            IF(_milestone.postponed = true)THEN
                                _total_postponed = (_total_postponed + 1);
                            END IF;

                            -- hitos completados
                            IF(_milestone.completed = true)THEN
                                _mil_completed = (_mil_completed + 1);  
                                _with_startmil = (_with_startmil + 1);
                            ELSE

                                IF _with_start = 0 THEN
                                    -- Hitos en sin iniciar
                                    _mil_without_progress := _mil_without_progress + 1;
                                ELSE
                                    -- Hitos en progreso
                                    _mil_in_progress := _mil_in_progress + 1;
                                END IF;

                            END IF;
                            
                        fetch cursor2 into _milestone;
                    end loop;
                    close cursor2;

                    -- total de iniciativas
                    _total_initiatives = (_total_initiatives + 1);

                    -- iniciativas cumplidas
                    IF (_initiative.completed_single = true) THEN
                        _ini_completed := _ini_completed + 1;
                    ELSE
                        IF _with_startmil = 0 THEN
                            -- iniciativas en progreso
                            _ini_without_progress := _ini_without_progress + 1;
                        ELSE
                            -- iniciativas sin iniciar
                            _ini_in_progress := _ini_in_progress + 1;
                        END IF;
                    END IF;

                fetch cursor1 into _initiative;
            end loop;
            close cursor1;

            select row_to_json(tb) as data from 
            (select 
                 _anio as year, 
                _total_milestones as total_milestones,
                _total_postponed as total_postponed,
                _mil_completed as with_start_mil,
                CONCAT(COALESCE(ROUND((_mil_completed * 100) / NULLIF(_total_milestones, 0)), 0),'%') as pct_with_start_mil,
                _mil_in_progress as with_progress_mil,
                CONCAT(COALESCE(ROUND((_mil_in_progress * 100) / NULLIF(_total_milestones, 0)), 0),'%') as pct_with_progress_mil,
                _mil_without_progress as without_start_mil,
                CONCAT(COALESCE(ROUND((_mil_without_progress * 100) / NULLIF(_total_milestones, 0)), 0),'%') as pct_without_start_mil,
                _total_initiatives as total_initiatives,
                _ini_completed as with_start_ini,
                CONCAT(COALESCE(ROUND((_ini_completed * 100) / NULLIF(_total_initiatives, 0)), 0),'%') as pct_with_start_ini,
                _ini_in_progress as with_progress_ini,
                CONCAT(COALESCE(ROUND((_ini_in_progress * 100) / NULLIF(_total_initiatives, 0)), 0),'%') as pct_with_progress_ini,
                _ini_without_progress as without_start_ini,
                CONCAT(COALESCE(ROUND((_ini_without_progress * 100) / NULLIF(_total_initiatives, 0)), 0),'%') as pct_without_start_ini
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
    pass
