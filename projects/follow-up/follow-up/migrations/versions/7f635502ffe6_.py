"""empty message

Revision ID: 7f635502ffe6
Revises: abdf95131a04
Create Date: 2026-04-22 16:50:33.466322

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '7f635502ffe6'
down_revision = 'abdf95131a04'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" DROP FUNCTION IF EXISTS plan.f_update_implementation_status(varchar); """)

    op.execute(""" 
        CREATE OR REPLACE FUNCTION plan.f_update_implementation_status(_initiative_oae_id character varying, _year integer)
         RETURNS json
         LANGUAGE plpgsql
        AS $function$
        DECLARE
            _is_all_completed boolean;
            _result JSON;
            _inssql varchar := '';
        BEGIN
            SET datestyle = 'ISO, DMY';

            SELECT COALESCE(bool_and(completed), false)
            INTO _is_all_completed
            FROM plan.activities_milestones
            WHERE initiative_oae_id = _initiative_oae_id::uuid
              AND type_id = 2 
              AND EXTRACT(YEAR FROM end_date) = _year;

            UPDATE plan.initiatives_completed_implement
            SET 
                completed_implement = _is_all_completed,
                update_at = now()
            WHERE initiative_oae_id = _initiative_oae_id::uuid
              AND anio = _year;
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
    op.execute(""" DROP FUNCTION plan.f_update_implementation_status(varchar, integer); """)

