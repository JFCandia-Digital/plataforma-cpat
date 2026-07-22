"""empty message

Revision ID: a751c290366b
Revises: f3dfcb75dab5
Create Date: 2026-04-16 15:19:54.901736

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a751c290366b'
down_revision = 'f3dfcb75dab5'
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

            SELECT bool_and(completed)
            INTO _is_all_completed
            FROM plan.activities_milestones
            WHERE initiative_oae_id = _initiative_oae_id::uuid
              AND type_id = 2 
              AND EXTRACT(YEAR FROM end_date) = _v_year_int;

            IF (_is_all_completed IS TRUE) THEN
                UPDATE plan.initiatives_completed_implement
                SET 
                    completed_implement = True,
                    update_at = now()
                WHERE initiative_oae_id = _initiative_oae_id::uuid
                  AND anio = _v_year_int;
            END IF;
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
