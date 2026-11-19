"""0154_agrega busqueda_api a cpat.preguntas

busqueda_api marca las preguntas que publica /cpat/v1/preguntas-respuestas de la
API pública. Es boolean, NOT NULL y por defecto false.

Valor inicial: true para las preguntas que tienen llave_api (las 54 de la 0150),
para que el endpoint muestre lo mismo que hasta ahora. Las demás quedan en false.

En otros ambientes la columna puede existir o no: se agrega solo si falta.

Revision ID: 839adb87d22b
Revises: eb9914fbf5db
Create Date: 2026-11-19 20:30:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "839adb87d22b"
down_revision = "eb9914fbf5db"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("ALTER TABLE cpat.preguntas ADD COLUMN IF NOT EXISTS busqueda_api boolean NOT NULL DEFAULT false")
    op.execute(
        "COMMENT ON COLUMN cpat.preguntas.busqueda_api IS "
        "'La pregunta se publica en /cpat/v1/preguntas-respuestas de la API pública.'"
    )
    op.execute("UPDATE cpat.preguntas SET busqueda_api = true WHERE llave_api IS NOT NULL AND NOT busqueda_api")


def downgrade():
    op.execute("ALTER TABLE cpat.preguntas DROP COLUMN IF EXISTS busqueda_api")
