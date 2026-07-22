"""empty message

Revision ID: cdce4f5fa8df
Revises: 1349ed2206f6
Create Date: 2025-03-14 08:41:00.142756

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'cdce4f5fa8df'
down_revision = '1349ed2206f6'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
                ALTER TABLE public.responses
                ALTER COLUMN question_id SET NOT NULL, 
                ALTER COLUMN oae_id SET NOT NULL, 
                ALTER COLUMN item_id SET NOT NULL;""")

def downgrade():
    pass
