"""empty message

Revision ID: 7e6cec8a9996
Revises: 5244b8a7a534
Create Date: 2025-03-24 10:01:08.519303

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '7e6cec8a9996'
down_revision = '5244b8a7a534'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'previous_responses',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('law_id', sa.Uuid(), nullable=False),
        sa.Column('law_name', sa.Text(), nullable=False),
        sa.Column('period_id', sa.Uuid(), nullable=False),
        sa.Column('period_name', sa.Text(), nullable=False),
        sa.Column('oae_id', sa.Uuid(), nullable=False),
        sa.Column('oae_code', sa.Text(), nullable=False),
        sa.Column('oae_name', sa.Text(), nullable=False),
        sa.Column('form_id', sa.Uuid(), nullable=True),
        sa.Column('law_metadata', sa.JSON(), nullable=True),
        sa.Column('form_metadata', sa.JSON(), nullable=True),
        sa.Column('active', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('update_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('law_id', 'period_id', 'oae_id', 'form_id', name='previous_responses_unique')
    )

def downgrade():
    op.drop_table('previous_responses')