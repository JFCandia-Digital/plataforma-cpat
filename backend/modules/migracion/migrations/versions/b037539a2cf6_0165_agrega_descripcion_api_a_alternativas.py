"""0165_agrega descripcion_api a cpat.alternativas

Agrega la columna descripcion_api a cpat.alternativas: text, nullable y por
defecto null. Las filas existentes quedan en null.

En otros ambientes la columna puede existir o no: se agrega solo si falta.

Revision ID: b037539a2cf6
Revises: f2d83ce90c75
Create Date: 2026-11-30 09:58:23.904112

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = "b037539a2cf6"
down_revision = "f2d83ce90c75"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("ALTER TABLE cpat.alternativas ADD COLUMN IF NOT EXISTS descripcion_api text DEFAULT NULL")


def downgrade():
    op.execute("ALTER TABLE cpat.alternativas DROP COLUMN IF EXISTS descripcion_api")
