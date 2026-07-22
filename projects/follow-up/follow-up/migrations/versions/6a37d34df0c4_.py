"""empty message

Revision ID: 6a37d34df0c4
Revises: 28c6c970a192
Create Date: 2025-07-31 08:56:46.796657

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '6a37d34df0c4'
down_revision = '28c6c970a192'
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column('questions_results', 'result_weighing',
                    new_column_name='score_result',
                    schema='plan')

def downgrade():
    op.alter_column('questions_results', 'score_result',
                    new_column_name='result_weighing',
                    schema='plan')

