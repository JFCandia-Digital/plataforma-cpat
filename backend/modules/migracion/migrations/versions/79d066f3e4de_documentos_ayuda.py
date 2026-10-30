"""documentos ayuda

Revision ID: 79d066f3e4de
Revises: 915b42680cd4
Create Date: 2023-06-29 13:42:55.652989

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "79d066f3e4de"
down_revision = "915b42680cd4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "doc_ayuda",
        sa.Column("id", sa.String(50), primary_key=True),
        sa.Column("pagina", sa.Integer, primary_key=True),
        sa.Column("creado_por", sa.Integer, nullable=False),
        sa.Column("modificado_por", sa.Integer, nullable=False),
        sa.Column("titulo", sa.String(255), nullable=False),
        sa.Column("contenido", sa.Text, nullable=False),
        sa.Column("button_link", sa.String(255), nullable=True),
        sa.Column("button_title", sa.String(255), nullable=True),
        sa.Column("fecha_creacion", sa.DateTime, nullable=False),
        sa.Column("fecha_actualizacion", sa.DateTime, nullable=False),
        schema="cpat",
    )


def downgrade() -> None:
    op.drop_table("doc_ayuda", schema="cpat")
