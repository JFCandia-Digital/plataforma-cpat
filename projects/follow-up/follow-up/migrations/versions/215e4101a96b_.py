"""empty message

Revision ID: 215e4101a96b
Revises: fd39f32e3f43
Create Date: 2025-10-30 22:39:12.400506

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '215e4101a96b'
down_revision = 'fd39f32e3f43'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    CREATE OR REPLACE FUNCTION plan.f_resume_plan(_oae_id character varying)
     RETURNS json
     LANGUAGE plpgsql
    AS $function$
    declare
        _inssql varchar := '';
        _result JSON;
        -- select * from plan.f_resume_plan('4991dc74-3dc2-46d7-ba6a-ff706de4e5b5');
    begin
        SET datestyle='ISO, DMY';
    
        raise notice 'oae: %', _oae_id;
    
        if((select count(1) from public.oae o where o.id::text = _oae_id) < 1) then
            return '{}'::json;
        else
            
            SELECT json_agg(tb) FROM (
                select 
                    '1' as "sequence",
                    'activities' AS type_reg, 
                    COUNT(1) AS count_reg,         
                    EXTRACT(YEAR FROM am1.end_date) AS anio    
                FROM plan.activities_milestones am1    
                WHERE am1.type_id = 1 AND am1.initiative_oae_id IN (          
                    SELECT id FROM plan.initiatives_oaes io WHERE io.oae_id = _oae_id::uuid
                )    
                GROUP BY EXTRACT(YEAR FROM am1.end_date) 
                UNION 
                SELECT 
                    '2' as "sequence",
                    'milestone' AS type_reg, 
                    COUNT(1) AS count_reg, 
                    EXTRACT(YEAR FROM am1.end_date) AS anio 
                    FROM plan.activities_milestones am1 
                WHERE am1.type_id = 2 AND am1.initiative_oae_id IN (
                    SELECT id FROM plan.initiatives_oaes io WHERE io.oae_id = _oae_id::uuid
                ) 
                GROUP BY EXTRACT(YEAR FROM am1.end_date) 
                UNION 
                select
                    '3' as "sequence",     
                    'initiatives' AS type_reg, 
                    COUNT(1) AS count_reg,
                    EXTRACT(YEAR FROM 
                        (
                            SELECT 
                                MAX(am.end_date) 
                            FROM plan.activities_milestones am 
                            where am.type_id = 2 AND io.oae_id = _oae_id::uuid and am.initiative_oae_id = io.id
                        )                         
                    ) as anio
                from plan.initiatives_oaes io 
                where io.oae_id = _oae_id::uuid
                GROUP BY EXTRACT(YEAR FROM 
                    (
                        SELECT 
                            MAX(am.end_date) 
                        FROM plan.activities_milestones am 
                        where am.type_id = 2 AND io.oae_id = _oae_id::uuid and am.initiative_oae_id = io.id
                    )
                )  
                ORDER BY sequence ASC, anio ASC
            ) tb 
            into _result;
          
            return _result;
        end if;
    exception
        when others then
            _inssql = 'Severe error detected in f_resume_plan: ' || SQLERRM || ';';
            raise notice '%', _inssql::text;
            return '{}'::json;
    end;
    $function$;
    """)


def downgrade():
    op.execute(""" DROP FUNCTION IF EXISTS plan.f_resume_plan(character varying) """)
