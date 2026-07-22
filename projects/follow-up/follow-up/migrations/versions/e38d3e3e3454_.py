"""

Revision ID: e38d3e3e3454
Revises: 9db6fbdffabb
Create Date: 2025-03-20 11:08:32.467232

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'e38d3e3e3454'
down_revision = '9db6fbdffabb'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
    'period_oae_state',
    sa.Column('id', sa.BigInteger(), primary_key=True, nullable=False, autoincrement=True),
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.Column('active', sa.Boolean(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('update_at', sa.DateTime(), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('id', name='period_oae_state_pkey'),
    sa.UniqueConstraint('name', name='period_oae_state_unq')
    )



def downgrade():
    op.drop_table('period_oae_state')
