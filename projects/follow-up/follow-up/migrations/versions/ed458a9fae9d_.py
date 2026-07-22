"""empty message

Revision ID: ed458a9fae9d
Revises: 31374e1ca6af
Create Date: 2025-03-28 15:01:27.586094

"""
from alembic import op

# revision identifiers, used by Alembic.
revision = 'ed458a9fae9d'
down_revision = '31374e1ca6af'
branch_labels = None
depends_on = None


def upgrade():
    op.create_unique_constraint('oae_unique', 'oae', ['codigo_oae'])


def downgrade():
    op.drop_constraint('oae_unique', 'oae', type_='unique')