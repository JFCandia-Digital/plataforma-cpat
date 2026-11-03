"""0142 new bigint id for respuestas

Revision ID: 10cef218f6da
Revises: 405b2ab23415
Create Date: 2024-01-18 16:44:34.467454

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "10cef218f6da"
down_revision = "405b2ab23415"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    Based on http://zemanta.github.io/2021/08/25/column-migration-from-int-to-bigint-in-postgresql/
    """
    # step 1: create new_id column
    op.execute("ALTER TABLE cpat.respuestas ADD COLUMN new_id BIGINT;")

    # step 2: copy the data from id to new_id
    op.execute("UPDATE cpat.respuestas SET new_id = id::bigint;")

    # step 3: drop the old id column
    op.execute("ALTER TABLE cpat.respuestas DROP COLUMN id;")

    # step 4: rename the new_id column to id
    op.execute("ALTER TABLE cpat.respuestas RENAME COLUMN new_id TO id;")

    # step 5: create the sequence
    op.execute("CREATE SEQUENCE cpat.respuestas_id_seq;")

    # step 6: set the sequence
    op.execute("ALTER TABLE cpat.respuestas ALTER COLUMN id SET DEFAULT nextval('cpat.respuestas_id_seq');")

    # step 7: set the sequence as primary key
    op.execute("ALTER TABLE cpat.respuestas ADD PRIMARY KEY (id);")

    # step 8: set column not null
    op.execute("ALTER TABLE cpat.respuestas ALTER COLUMN id SET NOT NULL;")

    # step 9: set the sequence as owner of the table
    op.execute("ALTER SEQUENCE cpat.respuestas_id_seq OWNED BY cpat.respuestas.id;")

    # step 10: set the start value of the sequence following the max value of the existing ids
    # En una base vacía MAX(id) es null. setval no acepta 0. is_called queda
    # en false solo en ese caso, para que el próximo id sea 1.
    op.execute(
        "SELECT setval('cpat.respuestas_id_seq', "
        "GREATEST(COALESCE((SELECT MAX(id) FROM cpat.respuestas), 1), 1), "
        "(SELECT MAX(id) FROM cpat.respuestas) IS NOT NULL);"
    )


def downgrade() -> None:
    pass
