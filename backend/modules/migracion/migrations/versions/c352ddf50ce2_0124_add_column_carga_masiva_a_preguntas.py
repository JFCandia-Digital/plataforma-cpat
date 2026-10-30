"""0124 add column carga masiva a preguntas

Revision ID: c352ddf50ce2
Revises: 785e5970d523
Create Date: 2023-11-21 21:07:18.180755

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "c352ddf50ce2"
down_revision = "785e5970d523"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("alter table cpat.preguntas add column carga_masiva bool default false;")
    op.execute(
        "update cpat.preguntas set carga_masiva = true where id_pregunta in (2, 3, 4, 5, 6, 68, 69, 8, 9, 11, 15, 18, 19, 20, 71, 23, 28, 29, 63, 30, 32, 100, 34, 35, 66, 67, 42, 59);"
    )


def downgrade() -> None:
    op.execute("alter table cpat.preguntas drop column carga_masiva;")
