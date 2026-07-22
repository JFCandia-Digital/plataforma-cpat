"""empty message

Revision ID: ac8d52d22573
Revises: a693d7c316c3
Create Date: 2026-01-21 10:23:58.474256

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'ac8d52d22573'
down_revision = 'a693d7c316c3'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" DROP FUNCTION IF EXISTS public.f_form_details(varchar, varchar); """)

    op.execute(""" DROP TYPE IF EXISTS public.t_form_details; """)

    op.execute("""
            CREATE TYPE public.t_form_details AS (
                law_id uuid,
                law_name text,
                law_description text,
                law_admin text,
                initiative_name text,
                initiative_description text,
                initiative_clase text,
                initiative_type text,
                axis_id uuid,
                axis_name text,
                axis_description text,
                form_id uuid,
                form_name text,
                form_description text,
                form_edit_date timestamp,
                form_edit_user_id uuid,
                form_edit_user_name varchar(50),
                initiative_id uuid,
                threshold_1 int4,
                threshold_2 int4,
                published bool,
                oae_id uuid,
                oae_name text,
                oae_codigo varchar(50),
                weighing int4,
                step_by_step varchar(50),
                progress varchar(50),
                period_id uuid,
                period_name text,
                period_start timestamp,
                period_end timestamp
            );
        """)

def downgrade():
    op.execute("DROP TYPE IF EXISTS public.t_form_details;")