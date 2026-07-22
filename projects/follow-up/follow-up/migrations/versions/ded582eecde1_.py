"""empty message

Revision ID: ded582eecde1
Revises: 8325fcbb5102
Create Date: 2026-03-10 14:51:04.402659

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'ded582eecde1'
down_revision = '8325fcbb5102'
branch_labels = None
depends_on = None


def upgrade():
    op.execute('ALTER TABLE plan.activities_catalogs ADD COLUMN IF NOT EXISTS type_milestone VARCHAR NULL')



def downgrade():
    op.execute('ALTER TABLE plan.activities_catalogs DROP COLUMN IF EXISTS type_milestone')

