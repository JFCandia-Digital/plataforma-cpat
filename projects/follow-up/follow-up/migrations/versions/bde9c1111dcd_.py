"""empty message

Revision ID: bde9c1111dcd
Revises: f80b5943da5b
Create Date: 2025-09-02 09:30:57.477443

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'bde9c1111dcd'
down_revision = 'f80b5943da5b'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('initiatives_catalogs', sa.Column('level', sa.String(), nullable=True), schema='plan')


def downgrade():
    op.drop_column('initiatives_catalogs', 'level', schema='plan')
