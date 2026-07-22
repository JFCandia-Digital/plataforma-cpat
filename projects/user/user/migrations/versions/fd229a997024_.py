"""empty message

Revision ID: fd229a997024
Revises: 32ab1d6b9055
Create Date: 2026-01-28 13:55:15.469421

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'fd229a997024'
down_revision = '32ab1d6b9055'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        UPDATE public.menu 
        SET route = 'admin-gestion-periodo-law_id-period_id' 
        WHERE route = 'admin-gestion-periodo-id';
    """)

def downgrade():
    op.execute("""
        UPDATE public.menu 
        SET route = 'admin-gestion-periodo-id' 
        WHERE route = 'admin-gestion-periodo-law_id-period_id';
    """)