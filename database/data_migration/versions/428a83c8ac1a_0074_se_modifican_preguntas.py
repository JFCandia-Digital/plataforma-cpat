"""0074 se modifican preguntas

Revision ID: 428a83c8ac1a
Revises: e9040f788b4b
Create Date: 2023-09-08 18:20:27.811269

"""
from alembic import op
import sqlalchemy as sa
from data_migration.utils import upsert_from


# revision identifiers, used by Alembic.
revision = '428a83c8ac1a'
down_revision = 'e9040f788b4b'
branch_labels = None
depends_on = None

target_schema = 'cpat'

def upgrade() -> None:
    upsert_from('sql_scripts/data/update_20230807/preguntas.csv','preguntas',target_schema,'id_pregunta')


def downgrade() -> None:
    pass
