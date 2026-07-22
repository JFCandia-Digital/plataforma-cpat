"""empty message

Revision ID: bcba69d9db40
Revises: a622de6846cb
Create Date: 2026-04-15 11:21:11.433945

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'bcba69d9db40'
down_revision = 'a622de6846cb'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE OR REPLACE FUNCTION plan.f_create_implement_status()
         RETURNS integer
         LANGUAGE plpgsql
        AS $function$
        DECLARE
            -- SQL Dinámico
            _inssql varchar := '';
            _milsql varchar := '';
            _count integer := 0;
            
            -- Records para los loops
            _initiative RECORD;
            _anio RECORD;

            -- refcursor para recorridos
            cursor1 refcursor;
            cursor2 refcursor;
            /*
            select * from plan.f_create_implement_status();
            */
        BEGIN
            SET datestyle='ISO, DMY';
            _inssql := 'select * from plan.initiatives_oaes where deleted_at is null';

            open cursor1 for execute _inssql;
            fetch cursor1 into _initiative;
                while found loop

                    _milsql := 'select id, EXTRACT(YEAR FROM am.end_date) as anio 
                        from plan.activities_milestones am 
                        where am.initiative_oae_id = ''' || _initiative.id || '''
                        and deleted_at is null
                        group by id, EXTRACT(YEAR FROM am.end_date)'; 

                    open cursor2 for execute _milsql;
                        fetch cursor2 into _anio;
                            while found loop

                                select count(1) from plan.initiatives_completed_implement 
                                where anio = _anio.anio and initiative_oae_id = _initiative.id 
                                and deleted_at is null into _count;

                                IF _count = 0 THEN

                                    INSERT INTO plan.initiatives_completed_implement
                                    (id, initiative_oae_id, anio, completed_implement, active, created_at, update_at)
                                    VALUES(gen_random_uuid(), _initiative.id, _anio.anio, false, true, now(), now());

                                END IF;

                            fetch cursor2 into _anio;
                        end loop;
                    close cursor2;

                fetch cursor1 into _initiative;
            end loop;
            close cursor1;

            RETURN 200;
        EXCEPTION
            WHEN OTHERS THEN
                _inssql := 'Error grave f_create_implement_status: ' || SQLERRM || ';';
                RAISE NOTICE '%', _inssql::text;
                RETURN 500;
        END;
        $function$;
""")


def downgrade():
    pass
