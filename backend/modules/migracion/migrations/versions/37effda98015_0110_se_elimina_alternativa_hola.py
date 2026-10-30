"""0110 se elimina alternativa 'Hola'

Revision ID: 37effda98015
Revises: 027c4408fbbe
Create Date: 2023-10-26 12:42:54.780370

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "37effda98015"
down_revision = "027c4408fbbe"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        delete from cpat.alternativas 
        where labels = 'Hola'
    """)


def downgrade() -> None:
    pass
