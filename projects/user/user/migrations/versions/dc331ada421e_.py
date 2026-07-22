"""empty message

Revision ID: dc331ada421e
Revises: ee90d21b3e8c
Create Date: 2025-03-31 10:08:53.323186

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'dc331ada421e'
down_revision = 'ee90d21b3e8c'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("DELETE FROM oae WHERE codigo_oae IS NULL;")
    op.alter_column('oae', 'codigo_oae', existing_type=sa.String(), nullable=False)


def downgrade():
    op.alter_column('oae', 'codigo_oae', existing_type=sa.String(), nullable=True)
