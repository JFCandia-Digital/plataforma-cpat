"""empty message

Revision ID: f04070effdd0
Revises: 3a65ccd85b5f
Create Date: 2025-04-14 10:44:06.890192

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = 'f04070effdd0'
down_revision = '3a65ccd85b5f'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    CREATE TYPE public.t_form_details AS (
        law_id uuid,
        law_name text,
        law_description text,
        law_admin uuid,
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
    op.execute("""
    DROP TYPE public.t_form_details;
    """)