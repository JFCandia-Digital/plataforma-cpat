"""0115 doc_description to text

Revision ID: f14f05dce9ce
Revises: 978f06d538f0
Create Date: 2023-11-08 19:16:27.472925

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "f14f05dce9ce"
down_revision = "978f06d538f0"
branch_labels = None
depends_on = None


# Update field doc_description from cpat.documentos from varchar(300) to TEXT


def upgrade() -> None:
    op.alter_column("documentos", "doc_description", type_=sa.TEXT, schema="cpat")


def downgrade() -> None:
    op.alter_column("documentos", "doc_description", type_=sa.VARCHAR(300), schema="cpat")
