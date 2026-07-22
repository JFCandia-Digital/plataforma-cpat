"""empty message

Revision ID: fd39f32e3f43
Revises: 878363f371f7
Create Date: 2025-10-28 17:24:12.297527

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'fd39f32e3f43'
down_revision = '878363f371f7'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" DROP FUNCTION IF EXISTS plan.f_status_check(character varying) """)
    op.execute("""
     CREATE OR REPLACE FUNCTION plan.f_status_check(_initiative_oae_id character varying)
     RETURNS integer
     LANGUAGE plpgsql
    AS $function$
    DECLARE
        _inssql varchar := '';
        _initiative RECORD;
        _milestone RECORD;
        _activity RECORD;
        _milestone_date RECORD;
        _start_date timestamp;
        _end_date timestamp;
        cursor1 refcursor;
        cursor2 refcursor;
        _activity_total integer := 0;
        _activity_completed integer := 0;
        _initiative_completed bool := false;
        -- select * from  plan.f_status_check('8e2b0b9d-3af4-4826-b949-ede3e0e2d2cf');
    BEGIN
        SET datestyle='ISO, DMY';
    
        select * from plan.initiatives_oaes where id = _initiative_oae_id::uuid into _initiative;
    
        if
            (_initiative."name" is not null) and 
            (_initiative.cost_id is not null) and 
            (_initiative.responsible_area_id is not null)
        then    
            _initiative_completed := true;
        end if;
    
        _inssql = 'select * from plan.activities_milestones am 
            where am.type_id = 1 and
            am.initiative_oae_id = ''' || _initiative.id || ''' 
            and am.deleted_at is null';
    
        _activity_total := 0;
        _activity_completed := 0;
    
        open cursor1 for execute _inssql;
        fetch cursor1 into _activity;
        while found loop
    
            _activity_total = (_activity_total + 1);
    
            if
                (_activity."name" is not null) and 
                (_activity.start_date is not null) and 
                (_activity.end_date is not null) 
            then
                _activity_completed = (_activity_completed + 1);
            end if;
    
            fetch cursor1 into _activity;
        end loop;
        close cursor1;
    
        -- Cambio de estado en iniciativa
        if (_activity_total = _activity_completed) and (_initiative_completed is true) then
            UPDATE plan.initiatives_oaes SET completed=true WHERE id=_initiative.id;
        else
            UPDATE plan.initiatives_oaes SET completed=false WHERE id=_initiative.id;
        end if;
    
        -- Seteo de fechas en hitos
    
        _inssql = 'select * from plan.activities_milestones am 
            where am.type_id = 2 and
            am.initiative_oae_id = ''' || _initiative.id || ''' 
            and am.deleted_at is null';
    
        open cursor2 for execute _inssql;
        fetch cursor2 into _milestone;
        while found loop
    
            select MIN(start_date) as start_date, MAX(end_date) as end_date 
            from plan.activities_milestones am 
            where am.type_id = 1 and 
            am.initiative_oae_id = _initiative.id and
            am.parent_id = _milestone."label" and
            am.deleted_at is null
            into _milestone_date;
    
            UPDATE plan.activities_milestones SET 
            start_date=_milestone_date.start_date, 
            end_date=_milestone_date.end_date
            WHERE id=_milestone.id;
    
            fetch cursor2 into _milestone;
        end loop;
        close cursor2;
    
        RETURN 200;
    EXCEPTION
        WHEN OTHERS THEN
            _inssql := 'Error grave f_status_check: ' || SQLERRM || ';';
            RAISE NOTICE '%', _inssql::text;
            RETURN 500;
    END;
    $function$;   
    """)


def downgrade():
    op.execute(""" DROP FUNCTION IF EXISTS plan.f_status_check(character varying) """)

