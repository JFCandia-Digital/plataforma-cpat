"""0047 add columnas instituciones

Revision ID: 5572d913e3ed
Revises: ce921151c2ad
Create Date: 2023-08-10 10:50:19.456976

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "5572d913e3ed"
down_revision = "ce921151c2ad"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("instituciones", sa.Column("sigla", sa.String, nullable=True), schema="cpat")
    op.add_column(
        "instituciones", sa.Column("indicador_transformacion_digital", sa.Boolean, nullable=True), schema="cpat"
    )


def downgrade() -> None:
    op.drop_column("instituciones", "sigla", schema="cpat")
    op.drop_column("instituciones", "indicador_transformacion_digital", schema="cpat")
