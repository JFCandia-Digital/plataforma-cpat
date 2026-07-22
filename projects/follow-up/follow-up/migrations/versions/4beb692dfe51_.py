"""

Revision ID: 4beb692dfe51
Revises: ab9731f538d2
Create Date: 2025-03-20 12:36:01.377839

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '4beb692dfe51'
down_revision = 'ab9731f538d2'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    INSERT INTO public.period_oae_state
    (id, "name", active, created_at, update_at, deleted_at)
    VALUES
    (1, 'En proceso', true, '2025-03-01 08:09:16.000', '2025-03-01 08:09:16.000', NULL),
    (2, 'En validación', true, '2025-03-01 08:09:16.000', '2025-03-01 08:09:16.000', NULL),
    (3, 'Enviado', true, '2025-03-01 08:09:16.000', '2025-03-01 08:09:16.000', NULL),
    (4, 'Rechazado', true, '2025-03-01 08:09:16.000', '2025-03-01 08:09:16.000', NULL);
    """)


def downgrade():
    op.execute("""
    DELETE FROM public.period_oae_state
    WHERE id IN (1, 2, 3, 4);
    """)
