"""empty message

Revision ID: d51ecc0e4d99
Revises: 4447933fe3ae
Create Date: 2025-08-13 19:16:09.174424

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'd51ecc0e4d99'
down_revision = '4447933fe3ae'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('subdimensions', sa.Column('label', sa.String(), nullable=True), schema='plan')

    op.create_unique_constraint(
        'subdimensions_unique_1',
        'subdimensions',
        ['instrument_id', 'label'],
        schema='plan'
    )


def downgrade():
    op.drop_column('subdimensions', 'label', schema='plan')

    op.drop_constraint(
        'subdimensions_unique_1',
        'subdimensions',
        type_='unique',
        schema='plan'
    )



