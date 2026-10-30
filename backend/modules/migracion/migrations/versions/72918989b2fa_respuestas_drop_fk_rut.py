"""respuestas_drop_fk_rut

Revision ID: 72918989b2fa
Revises: 67994879b460
Create Date: 2023-07-26 18:53:31.944072

"""

from alembic import op
import sqlalchemy as sa
from psycopg2.errors import UndefinedObject
from sqlalchemy.exc import ProgrammingError
import logging

logger = logging.getLogger(__name__)
# revision identifiers, used by Alembic.
revision = "72918989b2fa"
down_revision = "67994879b460"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("respuestas_rut_creador_fkey", "respuestas", type_="foreignkey", schema="cpat")


def downgrade() -> None:
    op.create_foreign_key(
        "respuestas_rut_creador_fkey",
        "respuestas",
        "usuarios",
        ["rut_creador"],
        ["rut"],
        source_schema="cpat",
        referent_schema="cpat",
    )
