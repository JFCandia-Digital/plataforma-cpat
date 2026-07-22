"""empty message

Revision ID: 843e13ed52ad
Revises: c9bc5a79697f
Create Date: 2025-10-14 17:53:19.009896

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '843e13ed52ad'
down_revision = 'c9bc5a79697f'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE OR REPLACE FUNCTION plan.f_registry_percentage_plan(_oae_id character varying)
         RETURNS integer
         LANGUAGE plpgsql
        AS $function$
        DECLARE
            _initiatives RECORD;
            _objetives RECORD;
            _inssql varchar := '';
            _weighing integer := 0;
            _count_total integer := 0;
            _count_completed integer := 0;
            _count integer := 0;
            cursor1 refcursor;
            -- select * from plan.f_registry_percentage_plan('d13143cf-0c4d-4fe6-87b8-0f3c7bf376d2')
        BEGIN
            SET datestyle='ISO, DMY';
        
            _inssql = 'select *, io.completed from plan.initiatives_oaes io where io.oae_id = ''' || _oae_id || ''' AND io.deleted_at IS NULL';
        
            OPEN cursor1 FOR EXECUTE _inssql;
            FETCH cursor1 INTO _initiatives;
            WHILE FOUND LOOP
        
                _count_total := (_count_total + 1);
                IF _initiatives.completed is true THEN
                    _count_completed := (_count_completed + 1);
                END IF;
        
            FETCH cursor1 INTO _initiatives;
            END LOOP;
            CLOSE cursor1;
        
            _weighing := ROUND((_count_completed * 100) / _count_total);
            IF _weighing > 100 THEN
                _weighing := 100;
            ELSE
                _weighing := ROUND(_weighing);
            END IF;
        
            select count(1) from plan.oae_objetives where oae_id = _oae_id::uuid into _count;
            IF (_count = 0) THEN
        
                INSERT INTO plan.oae_objetives
                (id, oae_id, percentage, active, created_at, update_at)
                VALUES(gen_random_uuid(), _oae_id::uuid, _weighing, true, now(), now());
        
            ELSE
        
                select * from plan.oae_objetives where oae_id = _oae_id::uuid into _objetives;
                UPDATE plan.oae_objetives SET update_at=now(), percentage=_weighing
                WHERE id=_objetives.id;
        
            END IF;
            
            RETURN _weighing;
        
        EXCEPTION
            WHEN OTHERS THEN
                _inssql := 'Error grave f_registry_percentage_plan: ' || SQLERRM || ';';
                RAISE NOTICE '%', _inssql::text;
                RETURN 500;
        END;
        $function$;
    """)

def downgrade():
    op.execute(""" DROP FUNCTION IF EXISTS  plan.f_registry_percentage_plan(character varying) """)
