"""0145 add new doc_ayuda

Revision ID: 2316865e1329
Revises: ccf96d894080
Create Date: 2024-02-21 17:59:05.012791

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "2316865e1329"
down_revision = "ccf96d894080"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Insert a new record to cpat.doc_ayuda
    op.execute(
        """
        INSERT INTO cpat.doc_ayuda (id, updated_by, title, "content", last_update, is_active, "section", "module") VALUES
        (19, 44444444, 'Equipo de trabajo', 'Lorem ipsum dolor sit amet, consectetur adipiscing elit.', '2024-12-12 19:05:49.339', true, 'Equipo de trabajo', 'Equipo de trabajo')
        """
    )


def downgrade() -> None:
    op.execute("DELETE from cpat.doc_ayuda where id=19")
