"""empty message

Revision ID: ee90d21b3e8c
Revises: 5e12810e26ed
Create Date: 2025-03-28 14:46:03.251778

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = 'ee90d21b3e8c'
down_revision = '5e12810e26ed'
branch_labels = None
depends_on = None


def upgrade():
    op.create_unique_constraint('oae_unique', 'oae', ['codigo_oae'])


def downgrade():
    op.drop_constraint('oae_unique', 'oae', type_='unique')