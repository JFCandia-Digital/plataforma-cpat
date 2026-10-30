"""0040 campo is_active table doc_ayuda

Revision ID: f513f307fcef
Revises: bc7e5d5e6821
Create Date: 2023-08-03 09:44:06.772780

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "f513f307fcef"
down_revision = "bc7e5d5e6821"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("doc_ayuda", sa.Column("is_active", sa.Boolean(), nullable=True), schema="cpat")


def downgrade() -> None:
    op.drop_column("doc_ayuda", "is_active", schema="cpat")
