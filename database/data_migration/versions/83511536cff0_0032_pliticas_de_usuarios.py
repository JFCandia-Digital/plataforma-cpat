"""0032 pliticas de usuarios

Revision ID: 83511536cff0
Revises: 72918989b2fa
Create Date: 2023-07-28 11:10:07.860385

"""
from alembic import op
import sqlalchemy as sa
from data_migration.utils import upsert_from


# revision identifiers, used by Alembic.
revision = '83511536cff0'
down_revision = '72918989b2fa'
branch_labels = None
depends_on = None

target_schema = 'cpat'

def upgrade() -> None:
    upsert_from('sql_scripts/data/politicas.csv','rutas', target_schema,'id')


def downgrade() -> None:
    pass
