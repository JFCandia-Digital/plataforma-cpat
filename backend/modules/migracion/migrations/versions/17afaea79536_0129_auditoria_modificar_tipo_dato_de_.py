"""0129 auditoria modificar tipo dato de registro afectado

Revision ID: 17afaea79536
Revises: 1d6dc580c549
Create Date: 2023-12-04 16:08:50.239160

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "17afaea79536"
down_revision = "1d6dc580c549"
branch_labels = None
depends_on = None


"""
Cambiar el tipo de dato de la columna registro_afectado a VARCHAR(255) 
para que acepte el codigo de procedimiento (ej. TR-SER00129-00003)
"""


def upgrade() -> None:
    op.alter_column("auditoria", "registro_afectado", type_=sa.String(255), schema="cpat")


def downgrade() -> None:
    # Volver a tipo int4
    op.alter_column("auditoria", "registro_afectado", type_=sa.Integer, schema="cpat")
