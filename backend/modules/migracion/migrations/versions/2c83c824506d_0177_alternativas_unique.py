"""0177_alternativas_unique

Revision ID: 2c83c824506d
Revises: 5ecb65eeb0c5
Create Date: 2026-12-17 14:27:14.247207

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '2c83c824506d'
down_revision = '5ecb65eeb0c5'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        """
        ALTER TABLE cpat.alternativas
        ADD CONSTRAINT alternativas_unique UNIQUE (id_pregunta, id_alternativa);
        """
    )


def downgrade():
    op.execute(
        """
        ALTER TABLE cpat.alternativas
        DROP CONSTRAINT IF EXISTS alternativas_unique;
        """
    )