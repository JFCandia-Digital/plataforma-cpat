"""empty message

Revision ID: 28c6c970a192
Revises: f749ad4cb710
Create Date: 2025-07-30 15:10:46.191911

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '28c6c970a192'
down_revision = 'f749ad4cb710'
branch_labels = None
depends_on = None


def upgrade():
    op.create_unique_constraint(
        constraint_name='criteria_unique_1',
        table_name='criteria',
        columns=['label'],
        schema='plan'
    )

def downgrade():
    op.drop_constraint(
        constraint_name='criteria_unique_1',
        table_name='criteria',
        schema='plan',
        type_='unique'
    )
