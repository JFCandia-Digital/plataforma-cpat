"""empty message

Revision ID: fa013a588e1b
Revises: a751c290366b
Create Date: 2026-04-17 13:46:05.641706

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'fa013a588e1b'
down_revision = 'a751c290366b'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE OR REPLACE FUNCTION plan.f_update_implementation_status(_initiative_oae_id character varying)
         RETURNS json
         LANGUAGE plpgsql
        AS $function$
        DECLARE
            _v_year_int integer;
            _is_all_completed boolean;
            _result JSON;
            _inssql varchar := '';
        BEGIN
            SET datestyle = 'ISO, DMY';
            _v_year_int := EXTRACT(YEAR FROM now())::integer;

            SELECT COALESCE(bool_and(completed), false)
            INTO _is_all_completed
            FROM plan.activities_milestones
            WHERE initiative_oae_id = _initiative_oae_id::uuid
              AND type_id = 2 
              AND EXTRACT(YEAR FROM end_date) = _v_year_int;

            UPDATE plan.initiatives_completed_implement
            SET 
                completed_implement = _is_all_completed,
                update_at = now()
            WHERE initiative_oae_id = _initiative_oae_id::uuid
              AND anio = _v_year_int;
            _result := json_build_object(
                'status', 'success',
                'initiative_oae_id', _initiative_oae_id);
            RETURN _result;
        EXCEPTION
            WHEN OTHERS THEN
                _inssql := 'Error grave in f_update_implementation_status: ' || SQLERRM || ';';
                RAISE NOTICE '%', _inssql::text;
                RETURN '{"code": 500, "error": "Internal Server Error" }'::json;
        END;
        $function$;
        """)


def downgrade():
    pass
