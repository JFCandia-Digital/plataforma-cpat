"""empty message

Revision ID: 0f6c8b001f23
Revises: 95920dfd9fe4
Create Date: 2026-01-29 11:53:56.503499

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0f6c8b001f23'
down_revision = '95920dfd9fe4'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE OR REPLACE FUNCTION public.f_insert_oae_dipres_records(anio INT)
         RETURNS json
         LANGUAGE plpgsql
        AS $function$
        declare
            _error_msg varchar := '';
            _row_count int;
        begin
            INSERT INTO public.oae_dipres_code (id, oae_id, codigo_dipres, anio, created_at, update_at)
                SELECT 
                    gen_random_uuid(),
                    id,           
                    codigo_dipres,
                    anio,
                    now(), 
                    now()
                FROM public.oae
                WHERE codigo_dipres IS NOT NULL;

            GET DIAGNOSTICS _row_count = ROW_COUNT; 

            return json_build_object(
                'status', 'success',
                'rows_inserted', _row_count,
                'period', anio
            );
        EXCEPTION
            WHEN OTHERS THEN
                _error_msg = 'Severe error detected in: f_insert_oae_dipres_records: ' || SQLERRM || ';';
                raise notice '%', _error_msg;
                return json_build_object('status', 'error', 'message', SQLERRM);
        end;
        $function$;
        """)


def downgrade():
    op.execute(""" DROP FUNCTION IF EXISTS public.f_insert_oae_dipres_records(int4); """)
