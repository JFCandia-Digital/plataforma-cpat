"""empty message

Revision ID: 804e50b83854
Revises: ce45a69db20b
Create Date: 2025-04-03 10:40:14.988920

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '804e50b83854'
down_revision = 'ce45a69db20b'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    DROP TYPE IF EXISTS public.t_estado_periodo;

    CREATE TYPE public.t_period_state AS (
        oae_id uuid,
        oae_code varchar(50),
        oae_name text,
        period_id uuid,
        period_name text,
        start_date timestamp,
        end_date timestamp,
        law_id uuid,
        law_name text,
        sent_at timestamp,
        oae_enabled bool,
        period_oae_state_id int4,
        period_oae_state_name varchar(50)
    );
    """)

def downgrade():
    op.execute("DROP TYPE public.t_period_state;")