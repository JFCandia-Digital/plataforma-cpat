"""013 update FK index_alternativas

Revision ID: aa1e5b15cef9
Revises: f5d33af0f9f5
Create Date: 2023-12-26 17:38:46.317386

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "aa1e5b15cef9"
down_revision = "f5d33af0f9f5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE cpat.respuestas ALTER COLUMN index_alternativa SET NOT NULL")


def downgrade() -> None:
    op.execute("ALTER TABLE cpat.respuestas ALTER COLUMN index_alternativa DROP NOT NULL;")
