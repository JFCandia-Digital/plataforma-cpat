"""empty message

Revision ID: 4dc6fea67316
Revises: ce6200973f49
Create Date: 2025-08-08 11:44:12.402847

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '4dc6fea67316'
down_revision = 'ce6200973f49'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        UPDATE public.menu
        SET route = 'backoffice-resultados'
        WHERE id = 36;
    """)


def downgrade():
    pass