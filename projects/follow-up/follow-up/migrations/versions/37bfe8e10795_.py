"""empty message

Revision ID: 37bfe8e10795
Revises: ed458a9fae9d
Create Date: 2025-03-31 10:03:07.658884

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '37bfe8e10795'
down_revision = 'ed458a9fae9d'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("DELETE FROM oae WHERE codigo_oae IS NULL;")
    op.alter_column('oae', 'codigo_oae', existing_type=sa.String(), nullable=False)


def downgrade():
    op.alter_column('oae', 'codigo_oae', existing_type=sa.String(), nullable=True)
