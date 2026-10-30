"""0118 add profile_destination field to notificaciones_automaticas

Revision ID: afb1956c32b4
Revises: 41a4cc975625
Create Date: 2023-11-13 12:01:09.386724

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "afb1956c32b4"
down_revision = "41a4cc975625"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "notificaciones_automaticas",
        sa.Column("profile_destination", sa.String(length=255), nullable=True),
        schema="cpat",
    )

    # Insert 'Autoridad institucional' into cpat.notificaciones_automaticas where ID = 4
    op.execute(
        "UPDATE cpat.notificaciones_automaticas SET profile_destination = 'Autoridad institucional' WHERE id = 4"
    )

    # Insert 'Coordinador de transformación digital' into cpat.notificaciones_automaticas where ID = 5
    op.execute(
        "UPDATE cpat.notificaciones_automaticas SET profile_destination = 'Coordinador de transformación digital' WHERE id = 5"
    )

    # Insert 'Editores' into cpat.notificaciones_automaticas where ID = 6
    op.execute("UPDATE cpat.notificaciones_automaticas SET profile_destination = 'Editores' WHERE id = 6")


def downgrade() -> None:
    op.drop_column("notificaciones_automaticas", "profile_destination", schema="cpat")
