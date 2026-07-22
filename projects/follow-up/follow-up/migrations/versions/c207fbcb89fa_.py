"""empty message

Revision ID: c207fbcb89fa
Revises: 589c9823a042
Create Date: 2026-04-27 13:21:29.414209

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c207fbcb89fa'
down_revision = '589c9823a042'
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column(
        'generated_files', 
        'name',
        existing_type=sa.String(length=25),
        type_=sa.Text(),
        nullable=False,
        schema='public'
    )

def downgrade():
    op.alter_column(
        'generated_files', 
        'name',
        existing_type=sa.Text(),
        type_=sa.String(length=25),
        nullable=False,
        schema='public'
    )