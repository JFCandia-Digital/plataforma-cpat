"""empty message

Revision ID: efbadc4e5f82
Revises: 0d5e1bac9c25
Create Date: 2025-08-27 15:19:12.517998

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'efbadc4e5f82'
down_revision = '0d5e1bac9c25'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        'initiatives_oaes',
        sa.Column('completed', sa.Boolean(), nullable=True, server_default=sa.text('false')),
        schema='plan'
    )


def downgrade():
    op.drop_column('initiatives_oaes', 'completed', schema='plan')
