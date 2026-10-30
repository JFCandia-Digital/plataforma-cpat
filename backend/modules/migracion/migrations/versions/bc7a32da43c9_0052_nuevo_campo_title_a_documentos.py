"""0052 nuevo campo title a documentos

Revision ID: bc7a32da43c9
Revises: f1a7362188df
Create Date: 2023-08-14 18:46:20.952066

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "bc7a32da43c9"
down_revision = "f1a7362188df"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("documentos", sa.Column("title", sa.String(length=255), nullable=True), schema="cpat")


def downgrade() -> None:
    op.drop_column("documentos", "title", schema="cpat")
