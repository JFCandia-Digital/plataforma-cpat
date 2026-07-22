"""empty message

Revision ID: 401bc6a8b69d
Revises: 830bf045ee4b
Create Date: 2025-08-26 15:16:41.097158

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '401bc6a8b69d'
down_revision = '830bf045ee4b'
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column(
        'activities_milestones',
        'start_date',
        existing_type=sa.TIMESTAMP(),
        nullable=True,
        schema='plan'
    )
    op.alter_column(
        'activities_milestones',
        'end_date',
        existing_type=sa.TIMESTAMP(),
        nullable=True,
        schema='plan'
    )

def downgrade():
    pass
