"""transacciones_canales

Revision ID: 2ad1d11acdcd
Revises: 72918989b2fa
Create Date: 2023-07-28 16:01:04.791926

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "2ad1d11acdcd"
down_revision = "72918989b2fa"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "canales",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("canal", sa.String, nullable=True),
        sa.Column("id_pregunta", sa.String, nullable=True),
        sa.Column("id_respuesta", sa.Integer),
        sa.Column("estado", sa.Boolean, nullable=True),
        schema="cpat",
    )

    op.execute(
        "INSERT INTO cpat.canales (id,canal,id_pregunta,id_respuesta,estado) VALUES (1,'Canal digital', 27, 98, True)"
    )
    op.execute(
        "INSERT INTO cpat.canales (id,canal,id_pregunta,id_respuesta,estado) VALUES (2,'Canal presencial', 27, 99, True)"
    )
    op.execute(
        "INSERT INTO cpat.canales (id,canal,id_pregunta,id_respuesta,estado) VALUES (3,'Canal telefónico', 27, 100, True)"
    )
    op.execute(
        "INSERT INTO cpat.canales (id,canal,id_pregunta,id_respuesta,estado) VALUES (4,'Módulos de autoatención', 27, 101, True)"
    )


def downgrade() -> None:
    op.drop_table("canales", schema="cpat")
