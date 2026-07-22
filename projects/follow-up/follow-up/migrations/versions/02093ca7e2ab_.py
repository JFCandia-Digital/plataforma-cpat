"""empty message

Revision ID: 02093ca7e2ab
Revises: b08b84375b86
Create Date: 2025-09-15 17:29:49.240276

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '02093ca7e2ab'
down_revision = 'b08b84375b86'
branch_labels = None
depends_on = None


def upgrade():
    op.drop_constraint('period_oae_id_fkey', 'period_plan', type_='foreignkey')
    op.drop_column('period_plan', 'period_oae_id')


def downgrade():
    pass
