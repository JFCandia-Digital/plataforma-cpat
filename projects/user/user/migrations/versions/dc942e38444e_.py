"""empty message

Revision ID: dc942e38444e
Revises: 108da2f5965d
Create Date: 2026-06-02 15:48:20.202088

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'dc942e38444e'
down_revision = '108da2f5965d'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" ALTER TABLE public.oae DROP COLUMN IF EXISTS colaboradores; """)


def downgrade():
    pass
