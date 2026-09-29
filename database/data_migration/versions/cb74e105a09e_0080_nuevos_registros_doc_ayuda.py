"""0080 nuevos registros doc_ayuda

Revision ID: cb74e105a09e
Revises: f8653f5f3281
Create Date: 2023-09-14 09:44:41.638432

"""
from alembic import op
import sqlalchemy as sa
from data_migration.utils import load_data_from_csv


# revision identifiers, used by Alembic.
revision = 'cb74e105a09e'
down_revision = 'f8653f5f3281'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # empty 'doc_ayuda' table of cpat schema
    op.execute("TRUNCATE TABLE cpat.doc_ayuda RESTART IDENTITY CASCADE")

    # insert new rows from csv file
    load_data_from_csv('sql_scripts/data/update_20230914/doc_ayuda.csv', 'doc_ayuda', 'cpat')



def downgrade() -> None:
    pass
