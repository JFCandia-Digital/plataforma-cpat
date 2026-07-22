"""

Revision ID: ee17fa180c06
Revises: 4beb692dfe51
Create Date: 2025-03-20 15:34:39.246864

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'ee17fa180c06'
down_revision = '4beb692dfe51'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    CREATE TYPE public.t_estado_periodo AS (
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
    op.execute("DROP TYPE public.t_estado_periodo;")
