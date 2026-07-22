"""empty message

Revision ID: f9322c4ba1ab
Revises: 0954849708e0
Create Date: 2025-08-12 18:00:36.657484

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f9322c4ba1ab'
down_revision = '0954849708e0'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        'criteria_questions',
        sa.Column('question_id', sa.Integer(), nullable=True),
        schema='plan'
    )


def downgrade():
    op.drop_column(
        'criteria_questions',
        'question_id',
        schema='plan'
    )
