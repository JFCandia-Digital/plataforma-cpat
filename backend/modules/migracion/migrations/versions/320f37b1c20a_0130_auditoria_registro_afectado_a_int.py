"""0130 auditoria registro afectado a int

Revision ID: 320f37b1c20a
Revises: 17afaea79536
Create Date: 2023-12-04 16:34:27.413380

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "320f37b1c20a"
down_revision = "17afaea79536"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Use the appropriate type cast in the USING clause
    op.execute(
        """
        ALTER TABLE cpat.auditoria
        ALTER COLUMN registro_afectado TYPE INTEGER
        USING CAST(registro_afectado AS INTEGER);
        """
    )


def downgrade() -> None:
    op.execute(
        """
        ALTER TABLE cpat.auditoria
        ALTER COLUMN registro_afectado TYPE VARCHAR(255)
        USING CAST(registro_afectado AS VARCHAR(255));        
        """
    )
