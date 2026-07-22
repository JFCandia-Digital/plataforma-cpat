"""empty message

Revision ID: d71df3741d9c
Revises: c7ab4a4ebf52
Create Date: 2025-12-29 10:27:25.152208

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB


# revision identifiers, used by Alembic.
revision = 'd71df3741d9c'
down_revision = 'c7ab4a4ebf52'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        ALTER TABLE public.question
        ADD COLUMN extension_file JSONB
        NOT NULL
        DEFAULT '[]';
    """)
    
def downgrade():
    op.execute(""" ALTER TABLE public.question DROP COLUMN extension_file; """)