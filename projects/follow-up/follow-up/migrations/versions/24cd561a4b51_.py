"""empty message

Revision ID: 24cd561a4b51
Revises: 0af014bd1e34
Create Date: 2025-06-16 09:50:18.060043

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '24cd561a4b51'
down_revision = '0af014bd1e34'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        ALTER TABLE public.item 
        ALTER COLUMN child_structure 
        TYPE jsonb 
        USING child_structure::jsonb::jsonb;
    """)

def downgrade():
    op.execute("""
        ALTER TABLE public.item 
        ALTER COLUMN child_structure 
        TYPE text 
        USING child_structure::text;
    """)
