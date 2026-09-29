"""0109 pregunta otras fuentes normativas sin clonable

Revision ID: 027c4408fbbe
Revises: 13e890a986cd
Create Date: 2023-10-26 12:27:36.422310

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '027c4408fbbe'
down_revision = '13e890a986cd'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ejecutar sql select from table cpat.preguntas
    op.execute("""
        update cpat.preguntas 
        set clonable = false 
        where id_pregunta = 12;

        update cpat.preguntas 
        set grupo_id = null
        where id_pregunta in (12, 13, 65);
    """ )



def downgrade() -> None:
    pass
