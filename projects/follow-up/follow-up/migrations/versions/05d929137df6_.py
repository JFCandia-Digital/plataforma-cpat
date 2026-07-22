"""empty message

Revision ID: 05d929137df6
Revises: eb9d20786f3f
Create Date: 2025-04-30 11:21:32.582003

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '05d929137df6'
down_revision = 'eb9d20786f3f'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('subgroup', sa.Column('description', sa.Text(), nullable=True))


def downgrade():
    op.drop_column('subgroup', 'description')
