"""0025_add_constraint_grupos

Revision ID: 7cd0c44d8180
Revises: 89e216724999
Create Date: 2023-07-14 12:09:33.291467

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "7cd0c44d8180"
down_revision = "89e216724999"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_unique_constraint("uq_grupos_oae_id_rut", "grupos", ["oae_id", "rut"], schema="cpat")


def downgrade() -> None:
    op.drop_constraint("uq_grupos_oae_id_rut", "grupos", schema="cpat")
