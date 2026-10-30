"""133 auditoria_null_registro_afectado

Revision ID: 4b71793a2750
Revises: 248823fc6bd0
Create Date: 2023-12-06 17:24:42.525041

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "4b71793a2750"
down_revision = "248823fc6bd0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE cpat.auditoria ALTER COLUMN registro_afectado DROP NOT NULL;
        """
    )


def downgrade() -> None:
    pass
