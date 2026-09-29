"""0082 update acciones tabla preguntas

Revision ID: 7dec829ef0ba
Revises: 0267942fe2e9
Create Date: 2023-09-19 14:22:18.521992

"""
from alembic import op
import sqlalchemy as sa
from data_migration.utils import upsert_from


# revision identifiers, used by Alembic.
revision = '7dec829ef0ba'
down_revision = '0267942fe2e9'
branch_labels = None
depends_on = None


def upgrade() -> None:
    upsert_from('sql_scripts/data/update_20230919/preguntas.csv', 'preguntas', 'cpat', 'id_pregunta', ['grupo_id'])


def downgrade() -> None:
    pass
