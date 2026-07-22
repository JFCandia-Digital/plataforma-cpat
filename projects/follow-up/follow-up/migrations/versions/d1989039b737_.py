"""empty message

Revision ID: d1989039b737
Revises: e604c413b0ba
Create Date: 2025-04-14 10:35:19.520258

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'd1989039b737'
down_revision = 'e604c413b0ba'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    ALTER TABLE public.form_oae_weighing ADD updated_by json default NULL;
    """)


def downgrade():
    pass
