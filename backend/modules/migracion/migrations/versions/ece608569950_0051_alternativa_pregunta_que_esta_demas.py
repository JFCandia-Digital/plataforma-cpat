"""0051 alternativa  pregunta que esta demas

Revision ID: ece608569950
Revises: ac9b51a89058
Create Date: 2023-08-11 16:44:41.521735

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "ece608569950"
down_revision = "ac9b51a89058"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("delete from cpat.respuestas r  where r.id_alternativa  = 157")
    op.execute("delete from cpat.alternativas where id_alternativa = 157")


def downgrade() -> None:
    pass
