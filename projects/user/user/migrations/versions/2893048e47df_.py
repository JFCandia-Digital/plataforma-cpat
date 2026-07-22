"""empty message

Revision ID: 2893048e47df
Revises: 61933d11f4ce
Create Date: 2025-07-01 11:10:44.498103

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '2893048e47df'
down_revision = '61933d11f4ce'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        UPDATE public."role"
        SET "displayName" = 'Editor'
        WHERE id = '3b471d26-1eb1-417f-98ad-f2351fe906ce';
    """)

def downgrade():
    pass
