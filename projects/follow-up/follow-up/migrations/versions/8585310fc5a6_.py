"""empty message

Revision ID: 8585310fc5a6
Revises: 31d3a1976cba
Create Date: 2025-04-10 10:56:56.735732

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '8585310fc5a6'
down_revision = '31d3a1976cba'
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
    op.execute("DROP TYPE public.t_form_details;")
