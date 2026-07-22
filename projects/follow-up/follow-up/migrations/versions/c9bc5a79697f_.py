"""empty message

Revision ID: c9bc5a79697f
Revises: 129f27c1cc63
Create Date: 2025-10-14 17:33:17.760413

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c9bc5a79697f'
down_revision = '129f27c1cc63'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('oae_objetives', sa.Column('percentage', sa.Integer(), nullable=True), schema='plan')


def downgrade():
    op.drop_column('oae_objetives', 'percentage', schema='plan')