"""empty message

Revision ID: 17d63deff4c2
Revises: 0f92755b0928
Create Date: 2025-08-28 16:43:56.306050

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '17d63deff4c2'
down_revision = '0f92755b0928'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        """
        CREATE OR REPLACE FUNCTION plan.f_status_check(_initiative_oae_id character varying)
        RETURNS integer
        LANGUAGE plpgsql
        AS $function$
        DECLARE
            _inssql varchar := '';
            _initiative RECORD;
            _activity RECORD;
            cursor1 refcursor;
            _activity_total integer := 0;
            _activity_completed integer := 0;
            _initiative_completed bool := false;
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

            if (_activity_total = _activity_completed) and (_initiative_completed is true) then
                UPDATE plan.initiatives_oaes SET completed=true WHERE id=_initiative.id;
            end if;

            RETURN 200;
        EXCEPTION
            WHEN OTHERS THEN
                _inssql := 'Error grave f_status_check: ' || SQLERRM || ';';
                RAISE NOTICE '%', _inssql::text;
                RETURN 500;
        END;
        $function$;
        """
    )

    op.execute("""
        CREATE OR REPLACE VIEW plan.v_estimated_costs AS
        SELECT plan_catalogs.cod_table AS id,
               plan_catalogs.des_table AS text
        FROM plan.plan_catalogs
        WHERE plan_catalogs.rel_table = 2
        ORDER BY plan_catalogs.sequence;
    """)

    op.execute("""
        CREATE OR REPLACE VIEW plan.v_responsible_area AS
        SELECT plan_catalogs.cod_table AS id,
               plan_catalogs.des_table AS text
        FROM plan.plan_catalogs
        WHERE plan_catalogs.rel_table = 1
        ORDER BY plan_catalogs.sequence;
    """)

def downgrade():
    op.execute("DROP FUNCTION IF EXISTS plan.f_status_check(character varying);")
    op.execute("DROP VIEW IF EXISTS plan.v_estimated_costs;")
    op.execute("DROP VIEW IF EXISTS plan.v_responsible_area;")
