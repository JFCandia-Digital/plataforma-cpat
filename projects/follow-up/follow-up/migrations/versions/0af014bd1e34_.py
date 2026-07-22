"""empty message

Revision ID: 0af014bd1e34
Revises: dbb95908d2ae
Create Date: 2025-06-13 16:25:15.212631

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0af014bd1e34'
down_revision = 'dbb95908d2ae'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('question', sa.Column('editable', sa.Boolean(), nullable=True))
    op.add_column('question', sa.Column('optional', sa.Boolean(), nullable=True))
    op.execute("ALTER TABLE question ALTER COLUMN editable SET DEFAULT false;")
    op.execute("ALTER TABLE question ALTER COLUMN optional SET DEFAULT false;")

def downgrade():
    op.drop_column('question', 'optional')
    op.drop_column('question', 'editable')
