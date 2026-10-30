"""0026 tabla documentos

Revision ID: 21a4c7d2648b
Revises: 7cd0c44d8180
Create Date: 2023-07-20 17:03:11.238127

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "21a4c7d2648b"
down_revision = "7cd0c44d8180"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "documentos",
        sa.Column("id", sa.String(50), primary_key=True),
        sa.Column("creado_por", sa.Integer, nullable=False),
        sa.Column("doc_title", sa.String(255), nullable=False),
        sa.Column("doc_description", sa.String(300), nullable=False),
        sa.Column("document_type", sa.String(10), default="pdf"),
        sa.Column("document_location", sa.String(255), nullable=True),
        sa.Column("document_size_mb", sa.Integer, nullable=False),
        sa.Column("publication_date", sa.DateTime, nullable=False),
        sa.Column("fecha_creacion", sa.DateTime, nullable=False),
        sa.Column("fecha_actualizacion", sa.DateTime, nullable=False),
        sa.Column("modificado_por", sa.Integer, nullable=False),
        schema="cpat",
    )


def downgrade() -> None:
    op.drop_table("documentos", schema="cpat")
