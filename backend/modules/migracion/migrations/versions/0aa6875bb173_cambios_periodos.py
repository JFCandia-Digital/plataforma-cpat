"""cambios_periodos

Revision ID: 0aa6875bb173
Revises: ac280be15b00
Create Date: 2023-06-27 14:11:19.124485

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "0aa6875bb173"
down_revision = "ac280be15b00"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("periodos", "contexto", nullable=True, schema="cpat")
    op.alter_column("periodos", "descripcion", nullable=True, schema="cpat")


def downgrade() -> None:
    pass
    # op.alter_column('periodos', 'contexto', nullable=False, schema='cpat')
    # op.alter_column('periodos', 'descripcion', nullable=False, schema='cpat')
