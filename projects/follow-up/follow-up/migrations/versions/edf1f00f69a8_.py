"""empty message

Revision ID: edf1f00f69a8
Revises: 522ff25ed6f8
Create Date: 2025-09-22 14:30:18.245256

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'edf1f00f69a8'
down_revision = '522ff25ed6f8'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        'instruments_oaes_statistics',
        sa.Column('not_applicable', sa.Boolean(), nullable=True, server_default=sa.text('false')),
        schema='plan'
    )


def downgrade():
    op.drop_column(
        'instruments_oaes_statistics',
        'not_applicable',
        schema='plan'
    )
