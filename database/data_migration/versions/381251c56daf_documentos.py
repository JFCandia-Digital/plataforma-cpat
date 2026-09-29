"""documentos

Revision ID: 381251c56daf
Revises: de678db5c1d0
Create Date: 2023-06-13 10:38:30.048556

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import delete, Table
from data_migration.utils import load_data, correct_bool, normalize_null, normaliza_value_null
from sqlalchemy import MetaData


# revision identifiers, used by Alembic.
revision = '381251c56daf'
down_revision = 'de678db5c1d0'
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
