"""0081 cambio perfil modulo gestion

Revision ID: 0267942fe2e9
Revises: cb74e105a09e
Create Date: 2023-09-14 11:40:04.439793

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "0267942fe2e9"
down_revision = "cb74e105a09e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("update cpat.accesos set validar_enviar = null  where modulo_id = 3; ")


def downgrade() -> None:
    pass
